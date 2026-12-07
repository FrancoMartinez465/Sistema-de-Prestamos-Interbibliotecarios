"""Proceso 3 (parte 2): ejemplares físicos. Proceso 6: consultar disponibilidad."""
import reloj
from database.conexion import transaccion
from excepciones import ReglaNegocio
from services import reglas
from services import validaciones as v

ESTADOS = ('DISPONIBLE', 'RESERVADO', 'EN_TRANSITO', 'EN_SEDE_DESTINO', 'PRESTADO', 'PENDIENTE_RETORNO',
           'EN_TRANSITO_RETORNO', 'EN_REPARACION', 'EXTRAVIADO', 'BAJA')
ESTADOS_FISICOS = ('BUENO', 'REGULAR', 'DANIADO', 'DESTRUIDO')

# Cambios que puede hacer el personal a mano (los demás los produce la circulación).
CAMBIOS_MANUALES = {
    'EN_REPARACION': ('DISPONIBLE',),
    'DISPONIBLE': ('EN_REPARACION', 'EXTRAVIADO'),
    'BAJA': ('DISPONIBLE', 'EN_REPARACION', 'EXTRAVIADO'),
}


class EjemplarService:
    def __init__(self, db_path, ejemplar_dao, historial_dao, libro_dao, sede_dao):
        self.db_path = db_path
        self.ejemplar_dao = ejemplar_dao
        self.historial_dao = historial_dao
        self.libro_dao = libro_dao
        self.sede_dao = sede_dao
        # Se asigna al armar los servicios (ver contenedor.py): evita una
        # dependencia circular con ReservaService.
        self.reservas = None

    def listar(self, filtros):
        return self.ejemplar_dao.listar(
            id_libro=v.entero(filtros, 'id_libro', obligatorio=False),
            id_sede=v.entero(filtros, 'id_sede', obligatorio=False),
            estado=v.opcion(filtros, 'estado', ESTADOS, obligatorio=False),
            texto=v.texto(filtros, 'texto', obligatorio=False))

    def obtener(self, id_ejemplar):
        ejemplar = reglas.obtener_o_error(self.ejemplar_dao, id_ejemplar, 'ejemplar')
        ejemplar['historial'] = self.historial_dao.listar(id_ejemplar=id_ejemplar)
        return ejemplar

    def crear(self, datos, sesion):
        ejemplar = {
            'codigo_inventario': v.texto(datos, 'codigo_inventario').upper(),
            'id_libro': v.entero(datos, 'id_libro'),
            'id_sede_propietaria': v.entero(datos, 'id_sede_propietaria', obligatorio=False) or sesion['id_sede'],
            'estado_fisico': v.opcion(datos, 'estado_fisico', ('BUENO', 'REGULAR'), obligatorio=False,
                                      defecto='BUENO'),
            'fecha_ingreso': reloj.texto_fecha(),
        }
        with transaccion(self.db_path) as cx:
            reglas.obtener_o_error(self.libro_dao, ejemplar['id_libro'], 'libro', cx)
            reglas.exigir_sede_activa(self.sede_dao, ejemplar['id_sede_propietaria'], cx)
            id_ejemplar = self.ejemplar_dao.crear(ejemplar, cx)
            self.historial_dao.crear({
                'id_ejemplar': id_ejemplar, 'estado_anterior': None, 'estado_nuevo': 'DISPONIBLE',
                'fecha_hora': reloj.texto_fecha_hora(), 'id_sede': ejemplar['id_sede_propietaria'],
                'id_empleado': sesion['id_empleado'], 'motivo': 'Alta en inventario',
            }, cx)
        return self.obtener(id_ejemplar)

    def disponibilidad(self, filtros):
        return self.ejemplar_dao.disponibilidad(
            id_libro=v.entero(filtros, 'id_libro', obligatorio=False),
            id_sede=v.entero(filtros, 'id_sede', obligatorio=False))

    # ------------------------------------------------ cambios de estado (uso común)
    def registrar_cambio(self, cx, ejemplar, estado_nuevo, id_empleado=None, id_sede=None, motivo=None,
                         **campos):
        """Cambia el estado del ejemplar y deja la fila de historial, dentro de
        la transacción del servicio que lo invoca. `campos` admite
        estado_fisico, id_sede_actual y fecha_baja."""
        cambios = dict(campos, estado_circulacion=estado_nuevo)
        if estado_nuevo == 'BAJA':
            cambios.setdefault('fecha_baja', reloj.texto_fecha())
        self.ejemplar_dao.actualizar(ejemplar['id_ejemplar'], cambios, cx)
        self.historial_dao.crear({
            'id_ejemplar': ejemplar['id_ejemplar'],
            'estado_anterior': ejemplar['estado_circulacion'],
            'estado_nuevo': estado_nuevo,
            'fecha_hora': reloj.texto_fecha_hora(),
            'id_sede': id_sede or campos.get('id_sede_actual') or ejemplar['id_sede_actual'],
            'id_empleado': id_empleado,
            'motivo': motivo,
        }, cx)
        ejemplar.update(cambios)
        return ejemplar

    def liberar(self, cx, ejemplar, pendientes, id_empleado=None, motivo=None, **campos):
        """Deja el ejemplar DISPONIBLE en su sede y, si hay socios esperando
        ese libro, se lo asigna al primero de la cola de reservas."""
        self.registrar_cambio(cx, ejemplar, 'DISPONIBLE', id_empleado, motivo=motivo, **campos)
        if self.reservas is not None:
            self.reservas.asignar_a_pendiente(cx, ejemplar, pendientes, id_empleado)

    # ---------------------------------------------------------- cambio manual
    def cambiar_estado(self, id_ejemplar, datos, sesion, notificar):
        estado_nuevo = v.opcion(datos, 'estado', tuple(CAMBIOS_MANUALES))
        estado_fisico = v.opcion(datos, 'estado_fisico', ESTADOS_FISICOS, obligatorio=False)
        motivo = v.texto(datos, 'motivo', obligatorio=False)
        pendientes = []
        with transaccion(self.db_path) as cx:
            ejemplar = reglas.obtener_o_error(self.ejemplar_dao, id_ejemplar, 'ejemplar', cx)
            actual = ejemplar['estado_circulacion']
            if actual not in CAMBIOS_MANUALES[estado_nuevo]:
                raise ReglaNegocio('CAMBIO_DE_ESTADO_INVALIDO',
                                   f'No se puede pasar un ejemplar de {actual} a {estado_nuevo}')
            if estado_fisico == 'DESTRUIDO' and estado_nuevo != 'BAJA':
                raise ReglaNegocio('CAMBIO_DE_ESTADO_INVALIDO', 'Un ejemplar destruido solo puede darse de baja')
            campos = {'estado_fisico': estado_fisico} if estado_fisico else {}
            argumentos = dict(id_empleado=sesion['id_empleado'], id_sede=sesion['id_sede'], motivo=motivo, **campos)
            if estado_nuevo == 'DISPONIBLE':
                if ejemplar['id_sede_actual'] != ejemplar['id_sede_propietaria']:
                    # Reparado o encontrado fuera de su sede: debe volver con un remito de retorno.
                    self.registrar_cambio(cx, ejemplar, 'PENDIENTE_RETORNO', **argumentos)
                else:
                    self.liberar(cx, ejemplar, pendientes, sesion['id_empleado'], motivo, **campos)
            else:
                self.registrar_cambio(cx, ejemplar, estado_nuevo, **argumentos)
        notificar(pendientes)
        return self.obtener(id_ejemplar)
