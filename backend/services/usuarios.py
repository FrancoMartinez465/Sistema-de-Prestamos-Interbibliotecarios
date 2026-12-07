"""Administración de empleados y de sus cuentas de usuario."""
from database.conexion import transaccion
from excepciones import ReglaNegocio
from services import reglas
from services import validaciones as v
from services.auth import hashear_password

ROLES = ('ADMIN', 'BIBLIOTECARIO', 'LOGISTICA')


class UsuarioService:
    def __init__(self, db_path, empleado_dao, usuario_dao, sede_dao):
        self.db_path = db_path
        self.empleado_dao = empleado_dao
        self.usuario_dao = usuario_dao
        self.sede_dao = sede_dao

    def listar(self):
        empleados = self.empleado_dao.listar()
        for empleado in empleados:
            empleado['activo'] = bool(empleado['activo'])
            empleado['usuario_activo'] = bool(empleado['usuario_activo'])
        return empleados

    def crear(self, datos):
        empleado = {
            'legajo': v.texto(datos, 'legajo'),
            'nombre': v.texto(datos, 'nombre'),
            'apellido': v.texto(datos, 'apellido'),
            'rol': v.opcion(datos, 'rol', ROLES),
            'id_sede': v.entero(datos, 'id_sede'),
        }
        username = v.texto(datos, 'username').lower()
        password_hash = hashear_password(v.texto(datos, 'password'))
        with transaccion(self.db_path) as cx:
            reglas.exigir_sede_activa(self.sede_dao, empleado['id_sede'], cx)
            id_empleado = self.empleado_dao.crear(empleado, cx)
            self.usuario_dao.crear({'id_empleado': id_empleado, 'username': username,
                                    'password_hash': password_hash}, cx)
        return self._obtener(id_empleado)

    def actualizar(self, id_empleado, datos, sesion):
        cambios = {}
        for campo in ('nombre', 'apellido'):
            if campo in datos:
                cambios[campo] = v.texto(datos, campo)
        if 'rol' in datos:
            cambios['rol'] = v.opcion(datos, 'rol', ROLES)
        if 'id_sede' in datos:
            cambios['id_sede'] = v.entero(datos, 'id_sede')
        activo = v.booleano(datos, 'activo', defecto=None)  # QA-09
        password = v.texto(datos, 'password', obligatorio=False)
        with transaccion(self.db_path) as cx:
            empleado = reglas.obtener_o_error(self.empleado_dao, id_empleado, 'empleado', cx)
            if 'id_sede' in cambios:
                reglas.exigir_sede_activa(self.sede_dao, cambios['id_sede'], cx)
            es_uno_mismo = id_empleado == sesion['id_empleado']
            if activo is False and es_uno_mismo:
                raise ReglaNegocio('NO_PUEDE_DESACTIVARSE', 'No puede desactivar su propio usuario')
            if es_uno_mismo and cambios.get('rol', empleado['rol']) != empleado['rol']:
                raise ReglaNegocio('NO_PUEDE_CAMBIAR_SU_ROL', 'No puede cambiar su propio rol')  # QA-03
            deja_de_ser_admin = empleado['rol'] == 'ADMIN' and empleado['activo'] and (
                cambios.get('rol', 'ADMIN') != 'ADMIN' or activo is False)
            if deja_de_ser_admin and self.empleado_dao.contar_admins_activos(excluir=id_empleado, cx=cx) == 0:
                raise ReglaNegocio('ULTIMO_ADMINISTRADOR',
                                   'Debe quedar al menos un administrador activo en el sistema')  # QA-03
            if activo is not None:
                cambios['activo'] = 1 if activo else 0
            self.empleado_dao.actualizar(id_empleado, cambios, cx)
            usuario = self.usuario_dao.obtener_por_empleado(id_empleado, cx)
            cambios_usuario = {}
            if activo is not None:
                cambios_usuario['activo'] = 1 if activo else 0
            if password:
                cambios_usuario['password_hash'] = hashear_password(password)
            if usuario and cambios_usuario:
                self.usuario_dao.actualizar(usuario['id_usuario'], cambios_usuario, cx)
                if password:
                    # Una contraseña reiniciada cierra las sesiones abiertas (QA-05).
                    self.usuario_dao.incrementar_version_sesion(usuario['id_usuario'], cx)
        return self._obtener(id_empleado)

    def _obtener(self, id_empleado):
        return next(e for e in self.listar() if e['id_empleado'] == id_empleado)
