"""Reserva como sujeto del patrón Observer.

Evento que notifica: RESERVA_DISPONIBLE, cuando se le asigna un ejemplar.
"""
from models.observable import EntidadObservable


class Reserva(EntidadObservable):
    def registrar_evento(self, tipo, mensaje):
        evento = super().registrar_evento(tipo, mensaje)
        evento['id_reserva'] = self.datos['id_reserva']
        return evento
