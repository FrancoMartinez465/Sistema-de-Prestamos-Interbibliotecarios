"""Control de fechas de vencimiento (validación de la consigna).

El paso del tiempo no es un cambio de estado que alguien provoque: este
proceso detecta lo vencido y recién ahí notifica (decisión 30, opción A).
Se ejecuta al iniciar el servidor y desde el botón "Procesar vencimientos".
"""
from datetime import timedelta

import config
import reloj
from database.conexion import transaccion
from services import textos


class VencimientoService:
    def __init__(self, db_path, prestamo_dao, notificacion_dao, socio_dao, reserva_service, notificaciones,
                 prestamo_service):
        self.db_path = db_path
        self.prestamo_dao = prestamo_dao
        self.notificacion_dao = notificacion_dao
        self.socio_dao = socio_dao
        self.reservas = reserva_service
        self.notificaciones = notificaciones
        self.prestamos = prestamo_service

    def procesar(self):
        pendientes = []
        hoy = reloj.hoy()
        with transaccion(self.db_path) as cx:
            vencidos = self.prestamo_dao.activos_vencidos(hoy.isoformat(), cx)
            for fila in vencidos:
                self.prestamo_dao.actualizar(fila['id_prestamo'], {'estado': 'VENCIDO'}, cx)
                prestamo = self.prestamo_dao.obtener_por_id(fila['id_prestamo'], cx)
                self.notificaciones.agregar(
                    pendientes, self.notificaciones.prestamo_observable(prestamo), 'VENCIDO',
                    f'El préstamo {prestamo["nro_prestamo"]} de "{prestamo["titulo"]}" venció el '
                    f'{textos.fecha(prestamo["fecha_vencimiento"])}. Devuélvalo para evitar recargos.')

            limite = hoy + timedelta(days=config.DIAS_AVISO_VENCIMIENTO)
            avisos = 0
            for fila in self.prestamo_dao.activos_por_vencer(hoy.isoformat(), limite.isoformat(), cx):
                if self.notificacion_dao.existe(fila['id_prestamo'], 'VENCIMIENTO_PROXIMO', cx):
                    continue
                prestamo = self.prestamo_dao.obtener_por_id(fila['id_prestamo'], cx)
                self.notificaciones.agregar(
                    pendientes, self.notificaciones.prestamo_observable(prestamo), 'VENCIMIENTO_PROXIMO',
                    f'El préstamo {prestamo["nro_prestamo"]} de "{prestamo["titulo"]}" vence el '
                    f'{textos.fecha(prestamo["fecha_vencimiento"])}.')
                avisos += 1

            reservas_expiradas = self.reservas.expirar_vencidas(cx, pendientes)
            # QA-08: préstamos que llegaron a destino y el socio no retiró a tiempo.
            limite = reloj.texto_fecha_hora(reloj.ahora() - timedelta(days=config.DIAS_RETIRO_PRESTAMO))
            no_retirados = self.prestamo_dao.listos_sin_retirar(limite, cx)
            for prestamo in no_retirados:
                self.prestamos.cancelar_listo_en(
                    cx, prestamo, pendientes, None,
                    f'No se retiró dentro de los {config.DIAS_RETIRO_PRESTAMO} días de plazo')
            socios_rehabilitados = self.socio_dao.rehabilitar_sin_sancion_vigente(hoy.isoformat(), cx)
        self.notificaciones.notificar(pendientes)
        return {
            'fecha_proceso': reloj.texto_fecha_hora(),
            'prestamos_vencidos': len(vencidos),
            'avisos_por_vencer': avisos,
            'reservas_expiradas': reservas_expiradas,
            'prestamos_no_retirados': len(no_retirados),
            'socios_rehabilitados': socios_rehabilitados,
            'notificaciones_emitidas': len(pendientes),
        }
