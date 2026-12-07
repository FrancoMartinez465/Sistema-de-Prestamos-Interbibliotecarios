from flask import Blueprint, jsonify, session

from api.seguridad import datos_json, requiere_roles, servicios, usuario_actual

bp = Blueprint('auth', __name__, url_prefix='/api/auth')


@bp.post('/login')
def login():
    usuario, version = servicios().auth.login(datos_json())
    session.clear()
    session['id_usuario'] = usuario['id_usuario']
    session['version'] = version  # QA-05
    session.permanent = True
    return jsonify(usuario)


@bp.post('/logout')
def logout():
    # QA-05: además de borrar la cookie, se invalidan sus copias en el servidor.
    if session.get('id_usuario'):
        servicios().auth.cerrar_sesion(session['id_usuario'])
    session.clear()
    return '', 204


@bp.get('/me')
@requiere_roles()
def me():
    return jsonify(usuario_actual())


@bp.put('/password')
@requiere_roles()
def cambiar_password():
    session['version'] = servicios().auth.cambiar_password(usuario_actual()['id_usuario'], datos_json())
    return '', 204
