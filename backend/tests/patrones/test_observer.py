"""Patrón Observer: Subject/Observer del material y el observador concreto."""
import pytest

from models.prestamo import Prestamo
from models.reserva import Reserva
from observer import Observer, Subject
from patrones.observadores import NotificacionObserver


class ObservadorEspia(Observer):
    def __init__(self):
        self.llamadas = 0

    def update(self):
        self.llamadas += 1


class NotificacionDAOFalso:
    """Reemplaza al DAO: guarda en memoria lo que el observador registra."""

    def __init__(self):
        self.creadas = []

    def crear(self, datos, cx=None):
        self.creadas.append(datos)
        return len(self.creadas)


def test_observer_es_una_interfaz_abstracta():
    with pytest.raises(TypeError):
        Observer()


def test_notify_avisa_a_todos_los_observadores_suscriptos():
    sujeto = Subject()
    observadores = [ObservadorEspia() for _ in range(3)]
    for observador in observadores:
        sujeto.attach(observador)
    sujeto.notify()
    sujeto.notify()
    assert [o.llamadas for o in observadores] == [2, 2, 2]


def test_sin_observadores_notify_no_falla():
    Subject().notify()


def test_el_observador_registra_el_evento_de_un_prestamo():
    dao = NotificacionDAOFalso()
    prestamo = Prestamo({'id_prestamo': 7, 'id_socio': 3})
    prestamo.attach(NotificacionObserver(prestamo, dao))
    prestamo.registrar_evento('VENCIDO', 'Su préstamo venció')
    prestamo.notify()
    assert len(dao.creadas) == 1
    notificacion = dao.creadas[0]
    assert notificacion['tipo'] == 'VENCIDO'
    assert notificacion['id_socio'] == 3
    assert notificacion['id_prestamo'] == 7
    assert notificacion['id_reserva'] is None
    assert notificacion['estado'] == 'ENVIADA'
    assert notificacion['canal'] == 'EMAIL'


def test_el_observador_registra_el_evento_de_una_reserva():
    dao = NotificacionDAOFalso()
    reserva = Reserva({'id_reserva': 4, 'id_socio': 9})
    reserva.attach(NotificacionObserver(reserva, dao))
    reserva.registrar_evento('RESERVA_DISPONIBLE', 'Su reserva está disponible')
    reserva.notify()
    assert dao.creadas[0]['id_reserva'] == 4
    assert dao.creadas[0]['id_prestamo'] is None


def test_sin_evento_cargado_el_observador_no_registra_nada():
    dao = NotificacionDAOFalso()
    prestamo = Prestamo({'id_prestamo': 1, 'id_socio': 1})
    prestamo.attach(NotificacionObserver(prestamo, dao))
    prestamo.notify()
    assert dao.creadas == []
