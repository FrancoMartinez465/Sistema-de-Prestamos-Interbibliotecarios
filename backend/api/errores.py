"""Traducción de errores a respuestas HTTP con el formato acordado:
{"error": {"codigo": "...", "mensaje": "..."}}
"""
from flask import jsonify, request
from werkzeug.exceptions import HTTPException

from excepciones import (DatosInvalidos, ErrorDominio, NoAutenticado, NoEncontrado, ReglaNegocio,
                         SinPermiso)

ESTADOS_HTTP = (
    (DatosInvalidos, 400),
    (NoAutenticado, 401),
    (SinPermiso, 403),
    (NoEncontrado, 404),
    (ReglaNegocio, 409),
)


def respuesta_error(codigo, mensaje, estado_http):
    return jsonify({'error': {'codigo': codigo, 'mensaje': mensaje}}), estado_http


def registrar_manejadores(app):
    @app.errorhandler(ErrorDominio)
    def error_dominio(error):
        estado = next((http for clase, http in ESTADOS_HTTP if isinstance(error, clase)), 400)
        return respuesta_error(error.codigo, error.mensaje, estado)

    @app.errorhandler(HTTPException)
    def error_http(error):
        if not request.path.startswith('/api/'):
            return error
        codigos = {404: 'RECURSO_INEXISTENTE', 405: 'METODO_NO_PERMITIDO', 413: 'CUERPO_DEMASIADO_GRANDE',
                   415: 'JSON_REQUERIDO'}
        mensajes = {404: 'La ruta pedida no existe', 405: 'El método no está permitido para esta ruta',
                    413: 'El pedido supera el tamaño máximo permitido',
                    415: 'El cuerpo del pedido debe ser JSON'}
        return respuesta_error(codigos.get(error.code, 'ERROR_HTTP'),
                               mensajes.get(error.code, error.description), error.code)

    @app.errorhandler(Exception)
    def error_inesperado(error):
        app.logger.exception('Error no controlado en %s %s', request.method, request.path)
        return respuesta_error('ERROR_INTERNO', 'Ocurrió un error inesperado en el servidor', 500)
