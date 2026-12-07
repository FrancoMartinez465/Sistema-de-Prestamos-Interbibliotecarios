from flask import Blueprint, jsonify

from api.seguridad import ADMIN, datos_json, requiere_roles, servicios, usuario_actual

bp = Blueprint('usuarios', __name__, url_prefix='/api/usuarios')


@bp.get('')
@requiere_roles(ADMIN)
def listar():
    return jsonify(servicios().usuarios.listar())


@bp.post('')
@requiere_roles(ADMIN)
def crear():
    return jsonify(servicios().usuarios.crear(datos_json())), 201


@bp.put('/<int:id_empleado>')
@requiere_roles(ADMIN)
def actualizar(id_empleado):
    return jsonify(servicios().usuarios.actualizar(id_empleado, datos_json(), usuario_actual()))
