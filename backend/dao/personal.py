from dao.base import SQLiteDAO


class EmpleadoDAO(SQLiteDAO):
    tabla = 'empleado'
    clave = 'id_empleado'
    columnas_actualizables = ('id_sede', 'nombre', 'apellido', 'rol', 'activo')

    def crear(self, datos, cx=None):
        return self._insertar('''
            INSERT INTO empleado (id_sede, legajo, nombre, apellido, rol, activo)
            VALUES (?, ?, ?, ?, ?, 1)
        ''', (datos['id_sede'], datos['legajo'], datos['nombre'], datos['apellido'], datos['rol']), cx)

    def listar(self, cx=None):
        """Empleados con su sede y su cuenta de usuario (JOIN, §13.10)."""
        return self._consultar_todos('''
            SELECT e.*, s.nombre AS sede, u.id_usuario, u.username, u.activo AS usuario_activo
            FROM empleado e
            JOIN sede s ON s.id_sede = e.id_sede
            LEFT JOIN usuario u ON u.id_empleado = e.id_empleado
            ORDER BY e.apellido, e.nombre
        ''', (), cx)

    def actualizar(self, id_empleado, datos, cx=None):
        return self._actualizar_campos(id_empleado, datos, cx)

    def contar_admins_activos(self, excluir=None, cx=None):
        """QA-03: el sistema no puede quedarse sin un administrador activo."""
        fila = self._consultar_uno('''
            SELECT COUNT(*) AS cantidad FROM empleado e JOIN usuario u ON u.id_empleado = e.id_empleado
            WHERE e.rol = 'ADMIN' AND e.activo = 1 AND u.activo = 1 AND e.id_empleado <> ?
        ''', (excluir or 0,), cx)
        return fila['cantidad']


class UsuarioDAO(SQLiteDAO):
    tabla = 'usuario'
    clave = 'id_usuario'
    columnas_actualizables = ('password_hash', 'activo')

    def crear(self, datos, cx=None):
        return self._insertar('''
            INSERT INTO usuario (id_empleado, username, password_hash, activo)
            VALUES (?, ?, ?, 1)
        ''', (datos['id_empleado'], datos['username'], datos['password_hash']), cx)

    def listar(self, cx=None):
        return self._consultar_todos('SELECT id_usuario, id_empleado, username, activo FROM usuario', (), cx)

    def _consulta_sesion(self, condicion, valor, cx):
        return self._consultar_uno(f'''
            SELECT u.id_usuario, u.username, u.password_hash, u.activo, u.version_sesion,
                   e.id_empleado, e.nombre, e.apellido, e.rol, e.id_sede, e.activo AS empleado_activo,
                   s.nombre AS sede
            FROM usuario u
            JOIN empleado e ON e.id_empleado = u.id_empleado
            JOIN sede s ON s.id_sede = e.id_sede
            WHERE {condicion} = ?
        ''', (valor,), cx)

    def obtener_por_username(self, username, cx=None):
        return self._consulta_sesion('u.username', username, cx)

    def obtener_sesion(self, id_usuario, cx=None):
        return self._consulta_sesion('u.id_usuario', id_usuario, cx)

    def incrementar_version_sesion(self, id_usuario, cx=None):
        """QA-05: invalida todas las cookies emitidas antes para este usuario."""
        self._ejecutar('UPDATE usuario SET version_sesion = version_sesion + 1 WHERE id_usuario = ?',
                       (id_usuario,), cx)
        return self._consultar_uno('SELECT version_sesion FROM usuario WHERE id_usuario = ?',
                                   (id_usuario,), cx)['version_sesion']

    def obtener_por_empleado(self, id_empleado, cx=None):
        return self._consultar_uno('SELECT * FROM usuario WHERE id_empleado = ?', (id_empleado,), cx)

    def actualizar(self, id_usuario, datos, cx=None):
        return self._actualizar_campos(id_usuario, datos, cx)
