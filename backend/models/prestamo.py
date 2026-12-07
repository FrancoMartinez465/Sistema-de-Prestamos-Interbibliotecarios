"""Préstamo como sujeto del patrón Observer.

Eventos que notifica: LISTO_PARA_RETIRO, VENCIMIENTO_PROXIMO, VENCIDO y
MULTA (decisión 22).
"""
from models.observable import EntidadObservable


class Prestamo(EntidadObservable):
    def registrar_evento(self, tipo, mensaje):
        evento = super().registrar_evento(tipo, mensaje)
        evento['id_prestamo'] = self.datos['id_prestamo']
        return evento
