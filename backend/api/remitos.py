from flask import Blueprint, jsonify

from api.seguridad import LOGISTICA, datos_json, filtros, requiere_roles, servicios, usuario_actual
from excepciones import NoEncontrado

bp = Blueprint('remitos', __name__, url_prefix='/api/remitos')

# Operaciones del ciclo de vida del remito (patrón State).
OPERACIONES = ('empaquetar', 'despachar', 'arribar', 'recibir', 'anular', 'extraviar')


@bp.get('')
@requiere_roles()
def listar():
    return jsonify(servicios().remitos.listar(filtros()))


@bp.post('')
@requiere_roles(LOGISTICA)
def crear():
    return jsonify(servicios().remitos.crear(datos_json(), usuario_actual())), 201


@bp.get('/<int:id_remito>')
@requiere_roles()
def obtener(id_remito):
    return jsonify(servicios().remitos.obtener(id_remito))


@bp.get('/<int:id_remito>/historial')
@requiere_roles()
def historial(id_remito):
    return jsonify(servicios().remitos.historial(id_remito))


@bp.post('/<int:id_remito>/<operacion>')
@requiere_roles(LOGISTICA)
def operar(id_remito, operacion):
    if operacion not in OPERACIONES:
        raise NoEncontrado('OPERACION_INEXISTENTE', f'Operación de remito desconocida: {operacion}')
    metodo = getattr(servicios().remitos, operacion)
    return jsonify(metodo(id_remito, datos_json(), usuario_actual()))
