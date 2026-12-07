from flask import Blueprint, jsonify

from api.seguridad import BIBLIOTECARIO, datos_json, filtros, requiere_roles, servicios, usuario_actual

bp = Blueprint('reservas', __name__, url_prefix='/api/reservas')


@bp.get('')
@requiere_roles()
def listar():
    return jsonify(servicios().reservas.listar(filtros()))


@bp.post('')
@requiere_roles(BIBLIOTECARIO)
def crear():
    return jsonify(servicios().reservas.crear(datos_json(), usuario_actual())), 201


@bp.get('/<int:id_reserva>')
@requiere_roles()
def obtener(id_reserva):
    return jsonify(servicios().reservas.obtener(id_reserva))


@bp.post('/<int:id_reserva>/cancelar')
@requiere_roles(BIBLIOTECARIO)
def cancelar(id_reserva):
    return jsonify(servicios().reservas.cancelar(id_reserva, usuario_actual()))
