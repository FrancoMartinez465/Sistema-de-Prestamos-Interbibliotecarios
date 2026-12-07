from flask import Blueprint, jsonify

from api.seguridad import ADMIN, datos_json, filtros, requiere_roles, servicios

bp = Blueprint('sedes', __name__, url_prefix='/api/sedes')


@bp.get('')
@requiere_roles()
def listar():
    return jsonify(servicios().sedes.listar(filtros()))


@bp.post('')
@requiere_roles(ADMIN)
def crear():
    return jsonify(servicios().sedes.crear(datos_json())), 201


@bp.get('/<int:id_sede>')
@requiere_roles()
def obtener(id_sede):
    return jsonify(servicios().sedes.obtener(id_sede))


@bp.put('/<int:id_sede>')
@requiere_roles(ADMIN)
def actualizar(id_sede):
    return jsonify(servicios().sedes.actualizar(id_sede, datos_json()))


@bp.post('/<int:id_sede>/baja')
@requiere_roles(ADMIN)
def dar_de_baja(id_sede):
    return jsonify(servicios().sedes.dar_de_baja(id_sede, datos_json()))


@bp.get('/<int:id_sede>/horarios')
@requiere_roles()
def listar_horarios(id_sede):
    return jsonify(servicios().sedes.obtener(id_sede)['horarios'])


@bp.post('/<int:id_sede>/horarios')
@requiere_roles(ADMIN)
def agregar_horario(id_sede):
    return jsonify(servicios().sedes.agregar_horario(id_sede, datos_json())), 201


@bp.delete('/<int:id_sede>/horarios/<int:id_horario>')
@requiere_roles(ADMIN)
def eliminar_horario(id_sede, id_horario):
    return jsonify(servicios().sedes.eliminar_horario(id_sede, id_horario))
