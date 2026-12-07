"""Autenticación de empleados (sesión por cookie, decisión confirmada)."""
from werkzeug.security import check_password_hash, generate_password_hash

from excepciones import DatosInvalidos, NoAutenticado
from services import validaciones as v

LONGITUD_MINIMA_PASSWORD = 6
# QA-15: hash ficticio para que un usuario inexistente tarde lo mismo que uno
# existente con contraseña incorrecta (evita enumerar usuarios por tiempo).
_HASH_FICTICIO = generate_password_hash('contraseña-ficticia-para-igualar-tiempos')


def hashear_password(password):
    if not password or len(password) < LONGITUD_MINIMA_PASSWORD:
        raise DatosInvalidos('PASSWORD_DEBIL',
                             f'La contraseña debe tener al menos {LONGITUD_MINIMA_PASSWORD} caracteres')
    return generate_password_hash(password)


def _datos_sesion(usuario):
    return {
        'id_usuario': usuario['id_usuario'],
        'username': usuario['username'],
        'id_empleado': usuario['id_empleado'],
        'nombre': usuario['nombre'],
        'apellido': usuario['apellido'],
        'rol': usuario['rol'],
        'id_sede': usuario['id_sede'],
        'sede': usuario['sede'],
    }


class AuthService:
    def __init__(self, usuario_dao):
        self.usuario_dao = usuario_dao

    def login(self, datos):
        """Devuelve (datos de la sesión, versión de sesión vigente)."""
        username = v.texto(datos, 'username', maximo=100).lower()  # QA-16
        password = v.texto(datos, 'password', maximo=200)
        usuario = self.usuario_dao.obtener_por_username(username)
        hash_a_verificar = usuario['password_hash'] if usuario else _HASH_FICTICIO
        clave_correcta = check_password_hash(hash_a_verificar, password)
        if usuario is None or not clave_correcta or not usuario['activo'] or not usuario['empleado_activo']:
            raise NoAutenticado('CREDENCIALES_INVALIDAS', 'Usuario o contraseña incorrectos')
        return _datos_sesion(usuario), usuario['version_sesion']

    def validar_sesion(self, id_usuario, version):
        """Relee el usuario en cada pedido: si fue desactivado, si le cambiaron
        el rol o si la cookie es de una versión de sesión anterior (logout o
        cambio de contraseña, QA-05), la sesión se actualiza o se corta."""
        usuario = self.usuario_dao.obtener_sesion(id_usuario)
        if (usuario is None or not usuario['activo'] or not usuario['empleado_activo']
                or usuario['version_sesion'] != version):
            return None
        return _datos_sesion(usuario)

    def cerrar_sesion(self, id_usuario):
        """QA-05: la cookie de Flask vive en el navegador; incrementar la
        versión hace que las copias anteriores dejen de servir."""
        self.usuario_dao.incrementar_version_sesion(id_usuario)

    def cambiar_password(self, id_usuario, datos):
        """Cambia la contraseña e invalida las demás sesiones. Devuelve la
        versión nueva para mantener la sesión actual."""
        actual = v.texto(datos, 'password_actual', maximo=200)
        nueva = v.texto(datos, 'password_nueva', maximo=200)
        usuario = self.usuario_dao.obtener_sesion(id_usuario)
        if usuario is None or not check_password_hash(usuario['password_hash'], actual):
            raise DatosInvalidos('PASSWORD_INCORRECTA', 'La contraseña actual no es correcta')
        self.usuario_dao.actualizar(id_usuario, {'password_hash': hashear_password(nueva)})
        return self.usuario_dao.incrementar_version_sesion(id_usuario)
