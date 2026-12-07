from flask import Blueprint, jsonify

from api.seguridad import ADMIN, BIBLIOTECARIO, datos_json, filtros, requiere_roles, servicios

bp = Blueprint('socios', __name__, url_prefix='/api/socios')


@bp.get('')
@requiere_roles()
def listar():
    return jsonify(servicios().socios.listar(filtros()))


@bp.post('')
@requiere_roles(ADMIN, BIBLIOTECARIO)
def crear():
    return jsonify(servicios().socios.crear(datos_json())), 201


@bp.get('/<int:id_socio>')
@requiere_roles()
def obtener(id_socio):
    return jsonify(servicios().socios.obtener(id_socio))


@bp.put('/<int:id_socio>')
@requiere_roles(ADMIN, BIBLIOTECARIO)
def actualizar(id_socio):
    return jsonify(servicios().socios.actualizar(id_socio, datos_json()))


@bp.post('/<int:id_socio>/inhabilitaciones')
@requiere_roles(ADMIN, BIBLIOTECARIO)
def inhabilitar(id_socio):
    return jsonify(servicios().socios.inhabilitar(id_socio, datos_json())), 201


@bp.post('/<int:id_socio>/rehabilitar')
@requiere_roles(ADMIN, BIBLIOTECARIO)
def rehabilitar(id_socio):
    return jsonify(servicios().socios.rehabilitar(id_socio))


@bp.get('/<int:id_socio>/historial-lecturas')
@requiere_roles()
def historial_lecturas(id_socio):
    return jsonify(servicios().socios.historial_lecturas(id_socio))
