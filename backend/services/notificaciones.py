"""Servicio de notificaciones: conecta los sujetos con su observador.

Uso desde otros servicios:
1. Durante la transacción, crean el sujeto con prestamo_observable() o
   reserva_observable(), le cargan el evento y lo agregan a una lista de
   pendientes.
2. Después del commit(), llaman a notificar(pendientes) (decisión 31): así
   el observador escribe en una transacción propia y no choca con el
   bloqueo de escritura de SQLite.
"""
import logging

from models.prestamo import Prestamo
from models.reserva import Reserva
from patrones.observadores import NotificacionObserver
from services import validaciones as v

TIPOS = ('VENCIMIENTO_PROXIMO', 'VENCIDO', 'RESERVA_DISPONIBLE', 'LISTO_PARA_RETIRO', 'MULTA',
         'PRESTAMO_CANCELADO')
registro = logging.getLogger(__name__)


class NotificacionService:
    def __init__(self, notificacion_dao):
        self.notificacion_dao = notificacion_dao

    def prestamo_observable(self, datos_prestamo):
        prestamo = Prestamo(datos_prestamo)
        prestamo.attach(NotificacionObserver(prestamo, self.notificacion_dao))
        return prestamo

    def reserva_observable(self, datos_reserva):
        reserva = Reserva(datos_reserva)
        reserva.attach(NotificacionObserver(reserva, self.notificacion_dao))
        return reserva

    @staticmethod
    def agregar(pendientes, sujeto, tipo, mensaje):
        """Guarda el par (sujeto, evento) para notificarlo después del commit."""
        pendientes.append((sujeto, sujeto.registrar_evento(tipo, mensaje)))

    @staticmethod
    def notificar(pendientes):
        """Se ejecuta después del commit. Si un aviso falla, la operación ya está
        guardada: se registra el error en el log y no se responde con un error
        al cliente (QA-23)."""
        for sujeto, evento in pendientes:
            sujeto.evento = evento
            try:
                sujeto.notify()
            except Exception:
                registro.exception('No se pudo registrar la notificación %s', evento.get('tipo'))

    def listar(self, filtros):
        return self.notificacion_dao.listar(
            id_socio=v.entero(filtros, 'id_socio', obligatorio=False),
            tipo=v.opcion(filtros, 'tipo', TIPOS, obligatorio=False))
