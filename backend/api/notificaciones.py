from flask import Blueprint, jsonify

from api.seguridad import filtros, requiere_roles, servicios

bp = Blueprint('notificaciones', __name__, url_prefix='/api/notificaciones')


@bp.get('')
@requiere_roles()
def listar():
    return jsonify(servicios().notificaciones.listar(filtros()))
