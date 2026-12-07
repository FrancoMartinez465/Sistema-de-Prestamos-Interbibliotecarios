"""Sesión por cookie, control de roles y utilidades comunes de las rutas."""
from functools import wraps

from flask import current_app, g, request, session

from excepciones import DatosInvalidos, NoAutenticado, SinPermiso

ADMIN = 'ADMIN'
BIBLIOTECARIO = 'BIBLIOTECARIO'
LOGISTICA = 'LOGISTICA'
TODOS = (ADMIN, BIBLIOTECARIO, LOGISTICA)


def servicios():
    return current_app.extensions['contenedor']


def requiere_roles(*roles):
    """Exige sesión iniciada y que el rol del usuario esté entre los permitidos.
    El usuario se relee en cada pedido: si fue desactivado, pierde el acceso."""
    permitidos = roles or TODOS

    def decorador(funcion):
        @wraps(funcion)
        def envoltura(*args, **kwargs):
            id_usuario = session.get('id_usuario')
            usuario = (servicios().auth.validar_sesion(id_usuario, session.get('version'))
                       if id_usuario else None)
            if usuario is None:
                session.clear()
                raise NoAutenticado('SESION_REQUERIDA', 'Debe iniciar sesión')
            if usuario['rol'] not in permitidos:
                raise SinPermiso('ROL_SIN_PERMISO', 'Su rol no tiene permiso para esta operación')
            g.usuario = usuario
            return funcion(*args, **kwargs)
        return envoltura
    return decorador


def usuario_actual():
    return g.usuario


def datos_json():
    datos = request.get_json(silent=True)
    if datos is None:
        if request.data:
            raise DatosInvalidos('JSON_INVALIDO', 'El cuerpo del pedido no es un JSON válido')
        return {}
    if not isinstance(datos, dict):
        raise DatosInvalidos('JSON_INVALIDO', 'El cuerpo del pedido debe ser un objeto JSON')
    return datos


def filtros():
    return request.args.to_dict()
