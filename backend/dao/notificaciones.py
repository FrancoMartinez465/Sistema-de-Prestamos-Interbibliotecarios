from dao.base import SQLiteDAO


class NotificacionDAO(SQLiteDAO):
    tabla = 'notificacion'
    clave = 'id_notificacion'

    def crear(self, datos, cx=None):
        return self._insertar('''
            INSERT INTO notificacion (id_socio, id_prestamo, id_reserva, tipo, canal, mensaje, fecha_envio, estado)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (datos['id_socio'], datos.get('id_prestamo'), datos.get('id_reserva'), datos['tipo'],
              datos['canal'], datos['mensaje'], datos['fecha_envio'], datos['estado']), cx)

    def listar(self, cx=None, id_socio=None, tipo=None, limite=200):
        sql = '''
            SELECT n.*, so.nro_socio, so.nombre || ' ' || so.apellido AS socio, so.email
            FROM notificacion n JOIN socio so ON so.id_socio = n.id_socio WHERE 1 = 1
        '''
        parametros = []
        if id_socio:
            sql += ' AND n.id_socio = ?'
            parametros.append(id_socio)
        if tipo:
            sql += ' AND n.tipo = ?'
            parametros.append(tipo)
        sql += ' ORDER BY n.id_notificacion DESC LIMIT ?'
        parametros.append(limite)
        return self._consultar_todos(sql, parametros, cx)

    def existe(self, id_prestamo, tipo, cx=None):
        fila = self._consultar_uno('''
            SELECT 1 AS hay FROM notificacion WHERE id_prestamo = ? AND tipo = ? LIMIT 1
        ''', (id_prestamo, tipo), cx)
        return fila is not None
