from flask import Blueprint, jsonify

from api.seguridad import ADMIN, BIBLIOTECARIO, datos_json, filtros, requiere_roles, servicios

bp = Blueprint('catalogo', __name__, url_prefix='/api')
EDITORES = (ADMIN, BIBLIOTECARIO)


# ---------------------------------------------------------------- libros
@bp.get('/libros')
@requiere_roles()
def listar_libros():
    return jsonify(servicios().catalogo.listar_libros(filtros()))


@bp.post('/libros')
@requiere_roles(*EDITORES)
def crear_libro():
    return jsonify(servicios().catalogo.crear_libro(datos_json())), 201


@bp.get('/libros/<int:id_libro>')
@requiere_roles()
def obtener_libro(id_libro):
    return jsonify(servicios().catalogo.obtener_libro(id_libro))


@bp.put('/libros/<int:id_libro>')
@requiere_roles(*EDITORES)
def actualizar_libro(id_libro):
    return jsonify(servicios().catalogo.actualizar_libro(id_libro, datos_json()))


# ---------------------------------------------------------------- autores
@bp.get('/autores')
@requiere_roles()
def listar_autores():
    return jsonify(servicios().catalogo.listar_autores())


@bp.post('/autores')
@requiere_roles(*EDITORES)
def crear_autor():
    return jsonify(servicios().catalogo.crear_autor(datos_json())), 201


@bp.put('/autores/<int:id_autor>')
@requiere_roles(*EDITORES)
def actualizar_autor(id_autor):
    return jsonify(servicios().catalogo.actualizar_autor(id_autor, datos_json()))


# ------------------------------------------------------------ editoriales
@bp.get('/editoriales')
@requiere_roles()
def listar_editoriales():
    return jsonify(servicios().catalogo.listar_editoriales())


@bp.post('/editoriales')
@requiere_roles(*EDITORES)
def crear_editorial():
    return jsonify(servicios().catalogo.crear_editorial(datos_json())), 201


@bp.put('/editoriales/<int:id_editorial>')
@requiere_roles(*EDITORES)
def actualizar_editorial(id_editorial):
    return jsonify(servicios().catalogo.actualizar_editorial(id_editorial, datos_json()))


# ------------------------------------------------------------- categorías
@bp.get('/categorias')
@requiere_roles()
def listar_categorias():
    return jsonify(servicios().catalogo.listar_categorias())


@bp.post('/categorias')
@requiere_roles(*EDITORES)
def crear_categoria():
    return jsonify(servicios().catalogo.crear_categoria(datos_json())), 201


@bp.put('/categorias/<int:id_categoria>')
@requiere_roles(*EDITORES)
def actualizar_categoria(id_categoria):
    return jsonify(servicios().catalogo.actualizar_categoria(id_categoria, datos_json()))
