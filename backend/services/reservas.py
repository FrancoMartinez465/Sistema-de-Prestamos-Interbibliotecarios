"""Proceso 7: gestionar reservas (cola de espera por libro)."""
from datetime import timedelta

import config
import reloj
from database.conexion import transaccion
from excepciones import ReglaNegocio
from services import reglas, textos
from services import validaciones as v

ESTADOS = ('PENDIENTE', 'ASIGNADA', 'CUMPLIDA', 'CANCELADA', 'EXPIRADA')


class ReservaService:
    def __init__(self, db_path, reserva_dao, socio_dao, inhabilitacion_dao, sede_dao, libro_dao,
                 ejemplar_dao, ejemplar_service, notificaciones):
        self.db_path = db_path
        self.reserva_dao = reserva_dao
        self.socio_dao = socio_dao
        self.inhabilitacion_dao = inhabilitacion_dao
        self.sede_dao = sede_dao
        self.libro_dao = libro_dao
        self.ejemplar_dao = ejemplar_dao
        self.ejemplares = ejemplar_service
        self.notificaciones = notificaciones

    def listar(self, filtros):
        return self.reserva_dao.listar(
            estado=v.opcion(filtros, 'estado', ESTADOS, obligatorio=False),
            id_socio=v.entero(filtros, 'id_socio', obligatorio=False),
            id_sede=v.entero(filtros, 'id_sede', obligatorio=False))

    def obtener(self, id_reserva):
        return reglas.obtener_o_error(self.reserva_dao, id_reserva, 'reserva')

    def crear(self, datos, sesion):
        id_socio = v.entero(datos, 'id_socio')
        id_libro = v.entero(datos, 'id_libro')
        id_sede_retiro = v.entero(datos, 'id_sede_retiro', obligatorio=False) or sesion['id_sede']
        pendientes = []
        with transaccion(self.db_path) as cx:
            reglas.exigir_socio_habilitado(self.socio_dao, self.inhabilitacion_dao, id_socio,
                                           reloj.texto_fecha(), cx)
            reglas.exigir_sede_activa(self.sede_dao, id_sede_retiro, cx)
            reglas.obtener_o_error(self.libro_dao, id_libro, 'libro', cx)
            if self.reserva_dao.buscar_activa(id_socio, id_libro, cx):
                raise ReglaNegocio('RESERVA_DUPLICADA', 'El socio ya tiene una reserva activa de ese libro')
            id_reserva = self.reserva_dao.crear({
                'id_socio': id_socio, 'id_libro': id_libro, 'id_sede_retiro': id_sede_retiro,
                'fecha_reserva': reloj.texto_fecha_hora(),
            }, cx)
            ejemplar = self.ejemplar_dao.buscar_disponible(id_libro, id_sede_retiro, cx)
            if ejemplar:
                reserva = self.reserva_dao.obtener_por_id(id_reserva, cx)
                self._asignar(cx, reserva, ejemplar, pendientes, sesion['id_empleado'])
        self.notificaciones.notificar(pendientes)
        return self.obtener(id_reserva)

    def cancelar(self, id_reserva, sesion):
        pendientes = []
        with transaccion(self.db_path) as cx:
            reserva = self.obtener_en(cx, id_reserva)
            if reserva['estado'] not in ('PENDIENTE', 'ASIGNADA'):
                raise ReglaNegocio('RESERVA_NO_CANCELABLE', f'La reserva está {reserva["estado"].lower()}')
            self.reserva_dao.actualizar(id_reserva, {'estado': 'CANCELADA'}, cx)
            self._liberar_ejemplar(cx, reserva, pendientes, sesion['id_empleado'], 'Reserva cancelada')
        self.notificaciones.notificar(pendientes)
        return self.obtener(id_reserva)

    def obtener_en(self, cx, id_reserva):
        return reglas.obtener_o_error(self.reserva_dao, id_reserva, 'reserva', cx)

    # ------------------------------------------------ uso desde otros servicios
    def asignar_a_pendiente(self, cx, ejemplar, pendientes, id_empleado=None):
        """Se llama cuando un ejemplar queda DISPONIBLE en su sede: si hay una
        reserva pendiente de ese libro, se le asigna (cola por antigüedad)."""
        reserva = self.reserva_dao.primera_pendiente(ejemplar['id_libro'], cx)
        if reserva is None:
            return None
        sede = self.sede_dao.obtener_por_id(ejemplar['id_sede_propietaria'], cx)
        if sede['estado'] != 'ACTIVA':
            return None
        self._asignar(cx, reserva, ejemplar, pendientes, id_empleado)
        return reserva

    def expirar_vencidas(self, cx, pendientes):
        """Reservas asignadas que el socio no retiró a tiempo: expiran y el
        ejemplar pasa al siguiente de la cola."""
        vencidas = self.reserva_dao.asignadas_vencidas(reloj.texto_fecha_hora(), cx)
        for reserva in vencidas:
            self.reserva_dao.actualizar(reserva['id_reserva'], {'estado': 'EXPIRADA'}, cx)
            self._liberar_ejemplar(cx, reserva, pendientes, None, 'Reserva expirada')
        return len(vencidas)

    # ------------------------------------------------------------- auxiliares
    def _asignar(self, cx, reserva, ejemplar, pendientes, id_empleado):
        ahora = reloj.ahora()
        self.reserva_dao.actualizar(reserva['id_reserva'], {
            'estado': 'ASIGNADA',
            'id_ejemplar_asignado': ejemplar['id_ejemplar'],
            'fecha_asignacion': reloj.texto_fecha_hora(ahora),
            'fecha_expiracion': reloj.texto_fecha_hora(ahora + timedelta(days=config.DIAS_RESERVA_ASIGNADA)),
        }, cx)
        self.ejemplares.registrar_cambio(cx, ejemplar, 'RESERVADO', id_empleado,
                                         motivo=f'Asignado a la reserva {reserva["id_reserva"]}')
        datos = self.reserva_dao.obtener_por_id(reserva['id_reserva'], cx)
        sujeto = self.notificaciones.reserva_observable(datos)
        self.notificaciones.agregar(
            pendientes, sujeto, 'RESERVA_DISPONIBLE',
            f'Su reserva de "{datos["titulo"]}" ya tiene un ejemplar asignado. Retírelo en la sede '
            f'{datos["sede_retiro"]} antes del {textos.fecha(datos["fecha_expiracion"])}.')

    def _liberar_ejemplar(self, cx, reserva, pendientes, id_empleado, motivo):
        if not reserva['id_ejemplar_asignado']:
            return
        ejemplar = self.ejemplar_dao.obtener_por_id(reserva['id_ejemplar_asignado'], cx)
        if ejemplar and ejemplar['estado_circulacion'] == 'RESERVADO':
            self.ejemplares.liberar(cx, ejemplar, pendientes, id_empleado, motivo)
