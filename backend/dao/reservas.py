from dao.base import SQLiteDAO

ESTADOS_ACTIVOS = ('PENDIENTE', 'ASIGNADA')


class ReservaDAO(SQLiteDAO):
    tabla = 'reserva'
    clave = 'id_reserva'
    columnas_actualizables = ('id_ejemplar_asignado', 'fecha_asignacion', 'fecha_expiracion', 'estado')

    _SELECT = '''
        SELECT r.*, so.nro_socio, so.nombre || ' ' || so.apellido AS socio,
               l.titulo, se.nombre AS sede_retiro, e.codigo_inventario
        FROM reserva r
        JOIN socio so ON so.id_socio = r.id_socio
        JOIN libro l ON l.id_libro = r.id_libro
        JOIN sede se ON se.id_sede = r.id_sede_retiro
        LEFT JOIN ejemplar e ON e.id_ejemplar = r.id_ejemplar_asignado
    '''

    def crear(self, datos, cx=None):
        return self._insertar('''
            INSERT INTO reserva (id_socio, id_libro, id_sede_retiro, fecha_reserva, estado)
            VALUES (?, ?, ?, ?, 'PENDIENTE')
        ''', (datos['id_socio'], datos['id_libro'], datos['id_sede_retiro'], datos['fecha_reserva']), cx)

    def obtener_por_id(self, id_reserva, cx=None):
        return self._consultar_uno(self._SELECT + ' WHERE r.id_reserva = ?', (id_reserva,), cx)

    def listar(self, cx=None, estado=None, id_socio=None, id_sede=None):
        sql = self._SELECT + ' WHERE 1 = 1'
        parametros = []
        if estado:
            sql += ' AND r.estado = ?'
            parametros.append(estado)
        if id_socio:
            sql += ' AND r.id_socio = ?'
            parametros.append(id_socio)
        if id_sede:
            sql += ' AND r.id_sede_retiro = ?'
            parametros.append(id_sede)
        return self._consultar_todos(sql + ' ORDER BY r.fecha_reserva DESC, r.id_reserva DESC', parametros, cx)

    def actualizar(self, id_reserva, datos, cx=None):
        return self._actualizar_campos(id_reserva, datos, cx)

    def buscar_activa(self, id_socio, id_libro, cx=None):
        return self._consultar_uno('''
            SELECT * FROM reserva WHERE id_socio = ? AND id_libro = ? AND estado IN (?, ?)
        ''', (id_socio, id_libro, *ESTADOS_ACTIVOS), cx)

    def primera_pendiente(self, id_libro, cx=None):
        """Cola de espera: la reserva pendiente más antigua del libro cuya
        sede de retiro sigue activa."""
        return self._consultar_uno('''
            SELECT r.* FROM reserva r JOIN sede s ON s.id_sede = r.id_sede_retiro
            WHERE r.id_libro = ? AND r.estado = 'PENDIENTE' AND s.estado = 'ACTIVA'
            ORDER BY r.fecha_reserva, r.id_reserva LIMIT 1
        ''', (id_libro,), cx)

    def contar_activas_por_sede(self, id_sede, cx=None):
        """QA-04: reservas que quedarían colgadas si la sede de retiro se da de baja."""
        fila = self._consultar_uno('''
            SELECT COUNT(*) AS cantidad FROM reserva WHERE id_sede_retiro = ? AND estado IN (?, ?)
        ''', (id_sede, *ESTADOS_ACTIVOS), cx)
        return fila['cantidad']

    def asignadas_vencidas(self, momento, cx=None):
        return self._consultar_todos('''
            SELECT * FROM reserva WHERE estado = 'ASIGNADA' AND fecha_expiracion < ?
        ''', (momento,), cx)
