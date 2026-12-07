"""Patrón Strategy: cálculo de multas (sin base de datos)."""
import pytest

import config
from patrones.estrategias_multa import (CalculadorMulta, DatosDevolucion, MultaPorAtraso, MultaPorDanio,
                                        MultaPorExtravio)
from services.devoluciones import elegir_estrategias


@pytest.mark.parametrize('dias', [1, 3, 10])
def test_multa_por_atraso_es_proporcional_a_los_dias(dias):
    assert MultaPorAtraso().calcular(DatosDevolucion(dias, 'BUENO')) == config.MULTA_POR_DIA_ATRASO * dias


def test_multa_por_danio_y_por_extravio_son_montos_fijos():
    devolucion = DatosDevolucion(0, 'DANIADO')
    assert MultaPorDanio().calcular(devolucion) == config.MULTA_POR_DANIO
    assert MultaPorExtravio().calcular(devolucion) == config.MULTA_POR_EXTRAVIO


def test_el_calculador_delega_en_la_estrategia_que_tiene_asignada():
    devolucion = DatosDevolucion(2, 'DANIADO')
    calculador = CalculadorMulta(MultaPorAtraso())
    assert calculador.calcular(devolucion) == config.MULTA_POR_DIA_ATRASO * 2
    assert calculador.motivo == 'ATRASO'
    calculador.set_estrategia(MultaPorDanio())
    assert calculador.calcular(devolucion) == config.MULTA_POR_DANIO
    assert calculador.motivo == 'DANIO'


@pytest.mark.parametrize('dias, estado_fisico, motivos', [
    (0, 'BUENO', []),
    (0, 'REGULAR', []),
    (4, 'BUENO', ['ATRASO']),
    (0, 'DANIADO', ['DANIO']),
    (2, 'DANIADO', ['ATRASO', 'DANIO']),
    (0, 'DESTRUIDO', ['EXTRAVIO']),
    (5, 'DESTRUIDO', ['ATRASO', 'EXTRAVIO']),
])
def test_seleccion_externa_de_estrategias(dias, estado_fisico, motivos):
    elegidas = elegir_estrategias(DatosDevolucion(dias, estado_fisico))
    assert [estrategia.motivo for estrategia in elegidas] == motivos
