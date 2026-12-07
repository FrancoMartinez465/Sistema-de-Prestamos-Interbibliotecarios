from flask import Blueprint, jsonify

from api.seguridad import ADMIN, BIBLIOTECARIO, datos_json, filtros, requiere_roles, servicios, usuario_actual

bp = Blueprint('ejemplares', __name__, url_prefix='/api')


@bp.get('/ejemplares')
@requiere_roles()
def listar():
    return jsonify(servicios().ejemplares.listar(filtros()))


@bp.post('/ejemplares')
@requiere_roles(ADMIN, BIBLIOTECARIO)
def crear():
    return jsonify(servicios().ejemplares.crear(datos_json(), usuario_actual())), 201


@bp.get('/ejemplares/<int:id_ejemplar>')
@requiere_roles()
def obtener(id_ejemplar):
    return jsonify(servicios().ejemplares.obtener(id_ejemplar))


@bp.post('/ejemplares/<int:id_ejemplar>/estado')
@requiere_roles(ADMIN, BIBLIOTECARIO)
def cambiar_estado(id_ejemplar):
    contenedor = servicios()
    return jsonify(contenedor.ejemplares.cambiar_estado(id_ejemplar, datos_json(), usuario_actual(),
                                                         contenedor.notificaciones.notificar))


@bp.get('/disponibilidad')
@requiere_roles()
def disponibilidad():
    return jsonify(servicios().ejemplares.disponibilidad(filtros()))
