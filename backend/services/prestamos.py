"""Proceso 4: registrar solicitudes de préstamo local e interbibliotecario.

Validaciones de la consigna que se aplican acá (services/reglas.py):
- no prestar ejemplares no disponibles;
- no prestar material a socios inhabilitados;
- no prestar ejemplares que no pertenezcan a la sede de origen;
- no iniciar préstamos hacia o desde una sede dada de baja;
- controlar fechas de vencimiento (se fijan al entregar).
"""
from datetime import timedelta

import config
import reloj
from database.conexion import transaccion
from excepciones import ReglaNegocio
from services import reglas
from services import validaciones as v

ESTADOS = ('SOLICITADO', 'EN_PREPARACION', 'EN_TRANSITO', 'LISTO_PARA_RETIRO', 'ACTIVO', 'VENCIDO',
           'DEVUELTO', 'RECHAZADO', 'CANCELADO', 'ABIERTOS')


class PrestamoService:
    def __init__(self, db_path, prestamo_dao, ejemplar_dao, reserva_dao, socio_dao, inhabilitacion_dao,
                 sede_dao, devolucion_dao, multa_dao, ejemplar_service, notificaciones):
        self.db_path = db_path
        self.prestamo_dao = prestamo_dao
        self.ejemplar_dao = ejemplar_dao
        self.reserva_dao = reserva_dao
        self.socio_dao = socio_dao
        self.inhabilitacion_dao = inhabilitacion_dao
        self.sede_dao = sede_dao
        self.devolucion_dao = devolucion_dao
        self.multa_dao = multa_dao
        self.ejemplares = ejemplar_service
        self.notificaciones = notificaciones

    def listar(self, filtros):
        return self.prestamo_dao.listar(
            estado=v.opcion(filtros, 'estado', ESTADOS, obligatorio=False),
            tipo=v.opcion(filtros, 'tipo', ('LOCAL', 'INTERBIBLIOTECARIO'), obligatorio=False),
            id_socio=v.entero(filtros, 'id_socio', obligatorio=False),
            id_sede=v.entero(filtros, 'id_sede', obligatorio=False),
            texto=v.texto(filtros, 'texto', obligatorio=False))

    def obtener(self, id_prestamo):
        prestamo = reglas.obtener_o_error(self.prestamo_dao, id_prestamo, 'prestamo')
        prestamo['devolucion'] = self.devolucion_dao.obtener_por_prestamo(id_prestamo)
        prestamo['multas'] = self.multa_dao.listar(id_prestamo=id_prestamo)
        return prestamo

    def registrar(self, datos, sesion):
        id_socio = v.entero(datos, 'id_socio')
        id_reserva = v.entero(datos, 'id_reserva', obligatorio=False)
        id_ejemplar = v.entero(datos, 'id_ejemplar', obligatorio=id_reserva is None)
        id_sede_origen_pedida = v.entero(datos, 'id_sede_origen', obligatorio=False)
        id_sede_destino = v.entero(datos, 'id_sede_destino', obligatorio=False)
        entregar_ahora = v.booleano(datos, 'entregar_ahora')  # QA-09
        pendientes = []
        with transaccion(self.db_path) as cx:
            hoy = reloj.texto_fecha()
            reglas.exigir_socio_habilitado(self.socio_dao, self.inhabilitacion_dao, id_socio, hoy, cx)

            reserva = None
            if id_reserva is not None:
                reserva = reglas.obtener_o_error(self.reserva_dao, id_reserva, 'reserva', cx)
                if reserva['estado'] != 'ASIGNADA' or reserva['id_socio'] != id_socio:
                    raise ReglaNegocio('RESERVA_NO_VALIDA',
                                       'La reserva no está asignada o pertenece a otro socio')
                # QA-02: con una reserva se presta el ejemplar asignado; otro dejaría
                # el reservado bloqueado para siempre.
                if id_ejemplar is not None and id_ejemplar != reserva['id_ejemplar_asignado']:
                    raise ReglaNegocio('RESERVA_EJEMPLAR_DISTINTO',
                                       'La reserva tiene asignado otro ejemplar')
                # QA-07: el destino es la sede de retiro que eligió el socio.
                if id_sede_destino is not None and id_sede_destino != reserva['id_sede_retiro']:
                    raise ReglaNegocio('RESERVA_SEDE_DISTINTA',
                                       f'La reserva se retira en la sede {reserva["sede_retiro"]}')
                id_ejemplar = reserva['id_ejemplar_asignado']
                id_sede_destino = reserva['id_sede_retiro']
            id_sede_destino = id_sede_destino or sesion['id_sede']  # decisión 33

            ejemplar = reglas.obtener_o_error(self.ejemplar_dao, id_ejemplar, 'ejemplar', cx)
            reglas.exigir_ejemplar_disponible(ejemplar, id_reserva, reserva)
            id_sede_origen = id_sede_origen_pedida or ejemplar['id_sede_propietaria']
            reglas.exigir_ejemplar_en_sede_origen(ejemplar, id_sede_origen)
            reglas.exigir_sede_activa(self.sede_dao, id_sede_origen, cx)
            reglas.exigir_sede_activa(self.sede_dao, id_sede_destino, cx)

            tipo = 'LOCAL' if id_sede_origen == id_sede_destino else 'INTERBIBLIOTECARIO'
            if entregar_ahora and tipo != 'LOCAL':
                raise ReglaNegocio('ENTREGA_NO_PERMITIDA',
                                   'Solo un préstamo local puede entregarse en el momento')
            nro = self.prestamo_dao.siguiente_numero(cx)
            id_prestamo = self.prestamo_dao.crear({
                'nro_prestamo': nro, 'tipo': tipo, 'id_socio': id_socio, 'id_ejemplar': id_ejemplar,
                'id_sede_origen': id_sede_origen, 'id_sede_destino': id_sede_destino,
                'id_reserva': id_reserva, 'id_empleado': sesion['id_empleado'],
                'fecha_solicitud': reloj.texto_fecha_hora(),
            }, cx)
            if ejemplar['estado_circulacion'] != 'RESERVADO':
                self.ejemplares.registrar_cambio(cx, ejemplar, 'RESERVADO', sesion['id_empleado'],
                                                 motivo=f'Préstamo {nro} solicitado')
            if reserva is not None:
                self.reserva_dao.actualizar(id_reserva, {'estado': 'CUMPLIDA'}, cx)
            if entregar_ahora:
                self._entregar_en(cx, self.prestamo_dao.obtener_por_id(id_prestamo, cx), sesion)
        self.notificaciones.notificar(pendientes)
        return self.obtener(id_prestamo)

    def entregar(self, id_prestamo, sesion):
        with transaccion(self.db_path) as cx:
            prestamo = reglas.obtener_o_error(self.prestamo_dao, id_prestamo, 'prestamo', cx)
            self._entregar_en(cx, prestamo, sesion)
        return self.obtener(id_prestamo)

    def _entregar_en(self, cx, prestamo, sesion):
        # QA-06: entrega el libro la sede donde el socio lo retira.
        if sesion['id_sede'] != prestamo['id_sede_destino']:
            raise ReglaNegocio('SEDE_INCORRECTA',
                               f'El préstamo se entrega en la sede {prestamo["sede_destino"]}')
        estado_esperado = 'SOLICITADO' if prestamo['tipo'] == 'LOCAL' else 'LISTO_PARA_RETIRO'
        if prestamo['estado'] != estado_esperado:
            raise ReglaNegocio('PRESTAMO_NO_ENTREGABLE',
                               f'Un préstamo {prestamo["tipo"].lower()} se entrega en estado '
                               f'{estado_esperado} (estado actual: {prestamo["estado"]})')
        hoy = reloj.hoy()
        reglas.exigir_socio_habilitado(self.socio_dao, self.inhabilitacion_dao, prestamo['id_socio'],
                                       hoy.isoformat(), cx)
        self.prestamo_dao.actualizar(prestamo['id_prestamo'], {
            'estado': 'ACTIVO',
            'fecha_entrega_socio': reloj.texto_fecha_hora(),
            'fecha_vencimiento': (hoy + timedelta(days=config.DIAS_PRESTAMO)).isoformat(),
        }, cx)
        ejemplar = self.ejemplar_dao.obtener_por_id(prestamo['id_ejemplar'], cx)
        self.ejemplares.registrar_cambio(cx, ejemplar, 'PRESTADO', sesion['id_empleado'],
                                         id_sede=prestamo['id_sede_destino'],
                                         motivo=f'Entregado al socio ({prestamo["nro_prestamo"]})')

    def cancelar(self, id_prestamo, sesion):
        """Cancela un préstamo SOLICITADO (todavía en su sede) o LISTO_PARA_RETIRO
        (ya en la sede destino: el ejemplar queda pendiente de retorno, QA-08)."""
        pendientes = []
        with transaccion(self.db_path) as cx:
            prestamo = reglas.obtener_o_error(self.prestamo_dao, id_prestamo, 'prestamo', cx)
            if prestamo['estado'] == 'LISTO_PARA_RETIRO':
                self.cancelar_listo_en(cx, prestamo, pendientes, sesion['id_empleado'],
                                       'El socio no retirará el libro')
            elif prestamo['estado'] == 'SOLICITADO':
                self.prestamo_dao.actualizar(id_prestamo, {'estado': 'CANCELADO'}, cx)
                ejemplar = self.ejemplar_dao.obtener_por_id(prestamo['id_ejemplar'], cx)
                self.ejemplares.liberar(cx, ejemplar, pendientes, sesion['id_empleado'],
                                        f'Préstamo {prestamo["nro_prestamo"]} cancelado')
            else:
                raise ReglaNegocio('PRESTAMO_NO_CANCELABLE',
                                   'Solo se cancela un préstamo solicitado o listo para retirar '
                                   f'(estado actual: {prestamo["estado"]})')
        self.notificaciones.notificar(pendientes)
        return self.obtener(id_prestamo)

    def cancelar_listo_en(self, cx, prestamo, pendientes, id_empleado, motivo):
        """El ejemplar está en la sede destino: queda pendiente de volver a su
        sede con un remito de retorno, y se avisa al socio (QA-08, QA-22)."""
        self.prestamo_dao.actualizar(prestamo['id_prestamo'], {'estado': 'CANCELADO'}, cx)
        ejemplar = self.ejemplar_dao.obtener_por_id(prestamo['id_ejemplar'], cx)
        self.ejemplares.registrar_cambio(cx, ejemplar, 'PENDIENTE_RETORNO', id_empleado,
                                         motivo=f'{motivo} ({prestamo["nro_prestamo"]})')
        datos = self.prestamo_dao.obtener_por_id(prestamo['id_prestamo'], cx)
        self.notificaciones.agregar(
            pendientes, self.notificaciones.prestamo_observable(datos), 'PRESTAMO_CANCELADO',
            f'Se canceló el préstamo {datos["nro_prestamo"]} de "{datos["titulo"]}": {motivo.lower()}.')
