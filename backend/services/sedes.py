"""Proceso 1: administrar las sedes de la red."""
import reloj
from database.conexion import transaccion
from excepciones import ReglaNegocio
from services import reglas
from services import validaciones as v

DIAS = ('LUN', 'MAR', 'MIE', 'JUE', 'VIE', 'SAB', 'DOM')
CAMPOS_TEXTO = ('nombre', 'calle', 'numero', 'localidad', 'provincia', 'telefono')


class SedeService:
    def __init__(self, db_path, sede_dao, horario_dao, prestamo_dao, remito_dao, ejemplar_dao, reserva_dao):
        self.db_path = db_path
        self.sede_dao = sede_dao
        self.horario_dao = horario_dao
        self.prestamo_dao = prestamo_dao
        self.remito_dao = remito_dao
        self.ejemplar_dao = ejemplar_dao
        self.reserva_dao = reserva_dao

    def listar(self, filtros):
        return self.sede_dao.listar(estado=v.opcion(filtros, 'estado', ('ACTIVA', 'BAJA'), obligatorio=False))

    def obtener(self, id_sede):
        sede = reglas.obtener_o_error(self.sede_dao, id_sede, 'sede')
        sede['horarios'] = self.horario_dao.listar(id_sede=id_sede)
        return sede

    def crear(self, datos):
        sede = {campo: v.texto(datos, campo) for campo in CAMPOS_TEXTO}
        sede['email'] = v.email(datos, 'email')
        sede['codigo_postal'] = v.texto(datos, 'codigo_postal', obligatorio=False)
        sede['fecha_alta'] = reloj.texto_fecha()
        return self.obtener(self.sede_dao.crear(sede))

    def actualizar(self, id_sede, datos):
        sede = reglas.obtener_o_error(self.sede_dao, id_sede, 'sede')
        if sede['estado'] == 'BAJA':
            raise ReglaNegocio('SEDE_DADA_DE_BAJA', 'No se puede modificar una sede dada de baja')
        cambios = {campo: v.texto(datos, campo) for campo in CAMPOS_TEXTO if campo in datos}
        if 'email' in datos:
            cambios['email'] = v.email(datos, 'email')
        if 'codigo_postal' in datos:
            cambios['codigo_postal'] = v.texto(datos, 'codigo_postal', obligatorio=False)
        self.sede_dao.actualizar(id_sede, cambios)
        return self.obtener(id_sede)

    def dar_de_baja(self, id_sede, datos):
        motivo = v.texto(datos, 'motivo')
        with transaccion(self.db_path) as cx:
            sede = reglas.exigir_sede_activa(self.sede_dao, id_sede, cx)
            # QA-04: además de préstamos y remitos en curso, la baja no puede dejar
            # ejemplares sin poder volver ni reservas sin sede de retiro.
            pendientes = {
                'préstamo(s) en curso': self.prestamo_dao.contar_abiertos_por_sede(id_sede, cx),
                'remito(s) en curso': self.remito_dao.contar_abiertos_por_sede(id_sede, cx),
                'reserva(s) activas para retirar allí': self.reserva_dao.contar_activas_por_sede(id_sede, cx),
            }
            ajenos, propios_fuera = self.ejemplar_dao.contar_fuera_de_lugar(id_sede, cx)
            pendientes['ejemplar(es) de otras sedes que deben volver a su sede'] = ajenos
            pendientes['ejemplar(es) propios en otras sedes que deben volver'] = propios_fuera
            detalle = [f'{cantidad} {descripcion}' for descripcion, cantidad in pendientes.items() if cantidad]
            if detalle:
                raise ReglaNegocio(
                    'SEDE_CON_OPERACIONES_ABIERTAS',
                    f'La sede {sede["nombre"]} tiene {", ".join(detalle)}; deben resolverse antes de darla de baja')
            self.sede_dao.dar_de_baja(id_sede, reloj.texto_fecha(), motivo, cx)
        return self.obtener(id_sede)

    # ------------------------------------------------------------- horarios
    def agregar_horario(self, id_sede, datos):
        horario = {
            'id_sede': id_sede,
            'dia_semana': v.opcion(datos, 'dia_semana', DIAS),
            'hora_apertura': v.hora(datos, 'hora_apertura'),
            'hora_cierre': v.hora(datos, 'hora_cierre'),
        }
        if horario['hora_apertura'] >= horario['hora_cierre']:
            raise ReglaNegocio('HORARIO_INVALIDO', 'La hora de apertura debe ser anterior a la de cierre')
        # Verificación y alta en la misma transacción (mismo patrón de carrera que QA-01).
        with transaccion(self.db_path) as cx:
            reglas.exigir_sede_activa(self.sede_dao, id_sede, cx)
            otro = self.horario_dao.superpuesto(id_sede, horario['dia_semana'], horario['hora_apertura'],
                                                horario['hora_cierre'], cx)
            if otro:
                raise ReglaNegocio('HORARIO_SUPERPUESTO',
                                   f'Se superpone con la franja {otro["hora_apertura"]}-{otro["hora_cierre"]}')  # QA-18
            self.horario_dao.crear(horario, cx)
        return self.horario_dao.listar(id_sede=id_sede)

    def eliminar_horario(self, id_sede, id_horario):
        horario = reglas.obtener_o_error(self.horario_dao, id_horario, 'horario')
        if horario['id_sede'] != id_sede:
            raise ReglaNegocio('HORARIO_DE_OTRA_SEDE', 'El horario no pertenece a la sede indicada')
        self.horario_dao.eliminar(id_horario)
        return self.horario_dao.listar(id_sede=id_sede)
