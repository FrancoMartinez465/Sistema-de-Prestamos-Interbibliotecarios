"""E2E-01: los avisos al socio usan montos, fechas y motivos legibles."""
import pytest

import config
import reloj
from services import textos


@pytest.mark.parametrize('monto, esperado', [
    (8000, '$ 8.000,00'), (500.5, '$ 500,50'), (1234567.891, '$ 1.234.567,89'), (0, '$ 0,00')])
def test_pesos_con_formato_argentino(monto, esperado):
    assert textos.pesos(monto) == esperado


@pytest.mark.parametrize('texto', ['2026-10-06', '2026-10-06 09:00:00'])
def test_fecha_con_formato_argentino(texto):
    assert textos.fecha(texto) == '06/10/2026'


def test_motivos_de_multa_en_castellano():
    assert [textos.motivo_multa(m) for m in ('ATRASO', 'DANIO', 'EXTRAVIO')] == ['atraso', 'daño', 'extravío']


def avisos(escenario, tipo):
    return [n['mensaje'] for n in escenario.s.notificaciones.listar({'id_socio': escenario.socio['id_socio']})
            if n['tipo'] == tipo]


def prestamo_local_entregado(escenario):
    return escenario.s.prestamos.registrar({'id_socio': escenario.socio['id_socio'],
                                            'id_ejemplar': escenario.ejemplar['id_ejemplar'],
                                            'entregar_ahora': True}, escenario.bib_centro)


def test_el_aviso_de_multa_muestra_monto_y_motivo_legibles(escenario):
    prestamo = prestamo_local_entregado(escenario)
    escenario.s.devoluciones.registrar(prestamo['id_prestamo'], {'estado_fisico_devuelto': 'DANIADO'},
                                       escenario.bib_centro)
    [mensaje] = avisos(escenario, 'MULTA')
    assert 'multa de $ 8.000,00 por daño' in mensaje


def test_el_aviso_de_vencido_muestra_la_fecha_legible(escenario):
    prestamo_local_entregado(escenario)  # vence el 15/09/2026
    reloj.avanzar(days=config.DIAS_PRESTAMO + 1)
    escenario.s.vencimientos.procesar()
    [mensaje] = avisos(escenario, 'VENCIDO')
    assert 'venció el 15/09/2026.' in mensaje


def test_el_aviso_de_cancelacion_no_repite_la_palabra_cancelado(escenario):
    prestamo = escenario.prestamo_interbibliotecario()
    escenario.llevar_a_destino(escenario.remito_envio(prestamo))
    escenario.s.prestamos.cancelar(prestamo['id_prestamo'], escenario.bib_norte)
    [mensaje] = avisos(escenario, 'PRESTAMO_CANCELADO')
    assert mensaje.lower().count('cancel') == 1
    assert mensaje.endswith(': el socio no retirará el libro.')
