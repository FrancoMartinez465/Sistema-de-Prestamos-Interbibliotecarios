from flask import Blueprint, jsonify

from api.seguridad import BIBLIOTECARIO, datos_json, filtros, requiere_roles, servicios, usuario_actual

bp = Blueprint('prestamos', __name__, url_prefix='/api')


@bp.get('/prestamos')
@requiere_roles()
def listar():
    return jsonify(servicios().prestamos.listar(filtros()))


@bp.post('/prestamos')
@requiere_roles(BIBLIOTECARIO)
def registrar():
    return jsonify(servicios().prestamos.registrar(datos_json(), usuario_actual())), 201


@bp.get('/prestamos/<int:id_prestamo>')
@requiere_roles()
def obtener(id_prestamo):
    return jsonify(servicios().prestamos.obtener(id_prestamo))


@bp.post('/prestamos/<int:id_prestamo>/entregar')
@requiere_roles(BIBLIOTECARIO)
def entregar(id_prestamo):
    return jsonify(servicios().prestamos.entregar(id_prestamo, usuario_actual()))


@bp.post('/prestamos/<int:id_prestamo>/cancelar')
@requiere_roles(BIBLIOTECARIO)
def cancelar(id_prestamo):
    return jsonify(servicios().prestamos.cancelar(id_prestamo, usuario_actual()))


@bp.post('/prestamos/<int:id_prestamo>/devolucion')
@requiere_roles(BIBLIOTECARIO)
def devolver(id_prestamo):
    return jsonify(servicios().devoluciones.registrar(id_prestamo, datos_json(), usuario_actual())), 201


@bp.get('/devoluciones')
@requiere_roles()
def listar_devoluciones():
    return jsonify(servicios().devoluciones.listar(filtros()))
