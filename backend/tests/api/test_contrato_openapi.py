"""El contrato docs/openapi.yaml debe coincidir con las rutas de Flask.

Acuerdo de trabajo en equipo: no se incorpora un endpoint sin documentarlo.
Requiere las dependencias de desarrollo (requirements-dev.txt); si no
están instaladas, las pruebas se omiten.
"""
import re

import pytest

import config

yaml = pytest.importorskip('yaml')
OPERACIONES_REMITO = ('empaquetar', 'despachar', 'arribar', 'recibir', 'anular', 'extraviar')


@pytest.fixture(scope='module')
def especificacion():
    return yaml.safe_load(config.OPENAPI_PATH.read_text(encoding='utf-8'))


def normalizar(metodo, ruta):
    return metodo.upper(), re.sub(r'\{\w+\}', '{}', ruta)


def rutas_flask(app):
    rutas = set()
    for regla in app.url_map.iter_rules():
        if not regla.rule.startswith('/api/') or regla.rule.startswith('/api/docs') \
                or regla.rule == '/api/openapi.yaml':
            continue
        ruta = re.sub(r'<(?:\w+:)?(\w+)>', r'{\1}', regla.rule[len('/api'):])
        for metodo in regla.methods - {'HEAD', 'OPTIONS'}:
            if '{operacion}' in ruta:
                rutas |= {normalizar(metodo, ruta.replace('{operacion}', o)) for o in OPERACIONES_REMITO}
            else:
                rutas.add(normalizar(metodo, ruta))
    return rutas


def test_la_especificacion_es_openapi_valida(especificacion):
    validador = pytest.importorskip('openapi_spec_validator')
    validador.validate(especificacion)


def test_cada_ruta_de_flask_esta_documentada_y_viceversa(cliente, especificacion):
    app = cliente.application
    documentadas = {normalizar(metodo, ruta) for ruta, operaciones in especificacion['paths'].items()
                    for metodo in operaciones if metodo in ('get', 'post', 'put', 'delete')}
    implementadas = rutas_flask(app)
    assert implementadas - documentadas == set(), 'Rutas sin documentar en openapi.yaml'
    assert documentadas - implementadas == set(), 'Rutas documentadas que no existen'
