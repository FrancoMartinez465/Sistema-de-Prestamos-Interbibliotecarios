"""Patrón Observer.

Transcripción del ejemplo de la cátedra (Patrones.pdf, págs. 15-16):
el Subject mantiene la lista de observadores y los notifica; el Observer
es una interfaz (clase abstracta) con el método update(), sin parámetros.
"""
from abc import ABC, abstractmethod


class Subject:
    def __init__(self):
        self._observers = []

    def attach(self, observer):
        self._observers.append(observer)

    def notify(self):
        for observer in self._observers:
            observer.update()


class Observer(ABC):
    @abstractmethod
    def update(self):
        """
        Todas las clases derivadas deben definir este
        método, para poder recibir notificaciones de actualización
        """
        pass
