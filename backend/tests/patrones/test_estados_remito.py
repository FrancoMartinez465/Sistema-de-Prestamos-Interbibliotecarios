"""Patrón State: ciclo de vida del remito (sin base de datos)."""
import pytest

from excepciones import TransicionInvalida
from models.remito import Remito
from patrones.estados_remito import ESTADOS, estado_desde_nombre

OPERACIONES = {
    'empaquetar': lambda r: r.empaquetar(),
    'despachar': lambda r: r.despachar(),
    'arribar': lambda r: r.arribar(),
    'recibir_conforme': lambda r: r.recibir(False),
    'recibir_con_incidencias': lambda r: r.recibir(True),
    'anular': lambda r: r.anular(),
    'extraviar': lambda r: r.extraviar(),
}

# Transiciones válidas: (estado de partida, operación) -> estado de llegada
VALIDAS = {
    ('GENERADO', 'empaquetar'): 'EMPAQUETADO',
    ('GENERADO', 'anular'): 'ANULADO',
    ('EMPAQUETADO', 'despachar'): 'DESPACHADO',
    ('EMPAQUETADO', 'anular'): 'ANULADO',
    ('DESPACHADO', 'arribar'): 'ARRIBADO',
    ('DESPACHADO', 'extraviar'): 'EXTRAVIADO',
    ('ARRIBADO', 'recibir_conforme'): 'RECIBIDO_CONFORME',
    ('ARRIBADO', 'recibir_con_incidencias'): 'RECIBIDO_CON_INCIDENCIAS',
}

INVALIDAS = [(estado, operacion) for estado in ESTADOS for operacion in OPERACIONES
             if (estado, operacion) not in VALIDAS]


def remito_en(estado):
    return Remito.desde_registro({'estado_actual': estado, 'id_remito': 1})


def test_un_remito_nuevo_empieza_generado_y_registra_la_transicion():
    remito = Remito()
    assert remito.estado_actual == 'GENERADO'
    assert remito.fecha_emision is not None
    assert remito.transiciones == [
        {'estado_anterior': None, 'estado_nuevo': 'GENERADO', 'fecha_hora': remito.fecha_emision}]


@pytest.mark.parametrize('partida, operacion', list(VALIDAS))
def test_transiciones_validas(partida, operacion):
    remito = remito_en(partida)
    OPERACIONES[operacion](remito)
    assert remito.estado_actual == VALIDAS[(partida, operacion)]
    assert [(t['estado_anterior'], t['estado_nuevo']) for t in remito.transiciones] == [
        (partida, VALIDAS[(partida, operacion)])]


@pytest.mark.parametrize('partida, operacion', INVALIDAS)
def test_transiciones_invalidas_se_rechazan_sin_cambiar_el_estado(partida, operacion):
    remito = remito_en(partida)
    with pytest.raises(TransicionInvalida):
        OPERACIONES[operacion](remito)
    assert remito.estado_actual == partida
    assert remito.transiciones == []


def test_camino_completo_con_siguiente():
    remito = Remito()
    for esperado in ('EMPAQUETADO', 'DESPACHADO', 'ARRIBADO', 'RECIBIDO_CONFORME'):
        remito.siguiente()
        assert remito.estado_actual == esperado
    assert remito.es_final
    with pytest.raises(TransicionInvalida):
        remito.siguiente()


def test_entrar_registra_fechas_de_despacho_y_recepcion():
    remito = remito_en('EMPAQUETADO')
    assert remito.fecha_despacho is None
    remito.despachar()
    assert remito.fecha_despacho is not None
    remito.arribar()
    remito.recibir(con_incidencias=False)
    assert remito.fecha_recepcion is not None


def test_restaurar_un_estado_no_genera_transicion():
    remito = remito_en('ARRIBADO')
    assert remito.transiciones == []
    assert remito.actual() == 'Arribado'


@pytest.mark.parametrize('nombre', list(ESTADOS))
def test_cada_estado_se_reconstruye_desde_su_nombre(nombre):
    assert estado_desde_nombre(nombre).nombre == nombre


def test_estado_desconocido():
    with pytest.raises(ValueError):
        estado_desde_nombre('VOLANDO')
