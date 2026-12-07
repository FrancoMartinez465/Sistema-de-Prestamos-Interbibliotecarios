"""Documentación de la API: docs/openapi.yaml servido con Swagger UI (decisión 35)."""
from flask import Blueprint, send_file
from flask_swagger_ui import get_swaggerui_blueprint

import config
from excepciones import NoEncontrado

bp = Blueprint('documentacion', __name__)

swagger = get_swaggerui_blueprint(
    '/api/docs', '/api/openapi.yaml',
    config={'app_name': 'Préstamos Interbibliotecarios - API', 'docExpansion': 'none'})


@bp.get('/api/openapi.yaml')
def openapi():
    if not config.OPENAPI_PATH.exists():
        raise NoEncontrado('DOCUMENTACION_INEXISTENTE', 'No se encontró docs/openapi.yaml')
    return send_file(config.OPENAPI_PATH, mimetype='application/yaml')
