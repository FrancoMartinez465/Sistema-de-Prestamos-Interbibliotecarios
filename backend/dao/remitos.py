from dao.base import SQLiteDAO

ESTADOS_ABIERTOS = ('GENERADO', 'EMPAQUETADO', 'DESPACHADO', 'ARRIBADO')
ESTADOS_FINALIZADOS = ('RECIBIDO_CONFORME', 'RECIBIDO_CON_INCIDENCIAS', 'EXTRAVIADO')


class RemitoDAO(SQLiteDAO):
    tabla = 'remito'
    clave = 'id_remito'
    columnas_actualizables = ('estado_actual', 'fecha_despacho', 'fecha_recepcion', 'observaciones')

    _SELECT = '''
        SELECT r.*, so.nombre AS sede_origen, sd.nombre AS sede_destino,
               (SELECT COUNT(*) FROM detalle_remito d WHERE d.id_remito = r.id_remito) AS cantidad_ejemplares
        FROM remito r
        JOIN sede so ON so.id_sede = r.id_sede_origen
        JOIN sede sd ON sd.id_sede = r.id_sede_destino
    '''

    def crear(self, datos, cx=None):
        return self._insertar('''
            INSERT INTO remito (nro_remito, tipo, id_sede_origen, id_sede_destino, fecha_emision,
                                estado_actual, transportista, observaciones)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (datos['nro_remito'], datos['tipo'], datos['id_sede_origen'], datos['id_sede_destino'],
              datos['fecha_emision'], datos['estado_actual'], datos.get('transportista'),
              datos.get('observaciones')), cx)

    def obtener_por_id(self, id_remito, cx=None):
        return self._consultar_uno(self._SELECT + ' WHERE r.id_remito = ?', (id_remito,), cx)

    def listar(self, cx=None, estado=None, tipo=None, id_sede=None):
        sql = self._SELECT + ' WHERE 1 = 1'
        parametros = []
        if estado == 'ABIERTOS':
            sql += ' AND r.estado_actual IN (?, ?, ?, ?)'
            parametros += ESTADOS_ABIERTOS
        elif estado:
            sql += ' AND r.estado_actual = ?'
            parametros.append(estado)
        if tipo:
            sql += ' AND r.tipo = ?'
            parametros.append(tipo)
        if id_sede:
            sql += ' AND (r.id_sede_origen = ? OR r.id_sede_destino = ?)'
            parametros += [id_sede, id_sede]
        return self._consultar_todos(sql + ' ORDER BY r.id_remito DESC', parametros, cx)

    def actualizar(self, id_remito, datos, cx=None):
        return self._actualizar_campos(id_remito, datos, cx)

    def siguiente_numero(self, cx=None):
        return self._siguiente_numero('R', cx)

    def contar_abiertos_por_sede(self, id_sede, cx=None):
        fila = self._consultar_uno('''
            SELECT COUNT(*) AS cantidad FROM remito
            WHERE (id_sede_origen = ? OR id_sede_destino = ?) AND estado_actual IN (?, ?, ?, ?)
        ''', (id_sede, id_sede, *ESTADOS_ABIERTOS), cx)
        return fila['cantidad']

    # ----------------------------------------------------------------- reportes
    def material_en_transito(self, id_sede=None, cx=None):
        """Reporte 1: ejemplares que viajan en remitos despachados o arribados."""
        sql = '''
            SELECT r.id_remito, r.nro_remito, r.tipo, r.estado_actual, r.fecha_despacho,
                   so.nombre AS sede_origen, sd.nombre AS sede_destino,
                   e.codigo_inventario, l.titulo, p.nro_prestamo
            FROM remito r
            JOIN detalle_remito d ON d.id_remito = r.id_remito
            JOIN ejemplar e ON e.id_ejemplar = d.id_ejemplar
            JOIN libro l ON l.id_libro = e.id_libro
            JOIN prestamo p ON p.id_prestamo = d.id_prestamo
            JOIN sede so ON so.id_sede = r.id_sede_origen
            JOIN sede sd ON sd.id_sede = r.id_sede_destino
            WHERE r.estado_actual IN ('DESPACHADO', 'ARRIBADO')
        '''
        parametros = []
        if id_sede:
            sql += ' AND (r.id_sede_origen = ? OR r.id_sede_destino = ?)'
            parametros += [id_sede, id_sede]
        return self._consultar_todos(sql + ' ORDER BY r.fecha_despacho', parametros, cx)

    def reporte_por_estado(self, desde=None, hasta=None, cx=None):
        """Reporte 3: cantidad de remitos por estado en el período."""
        sql, parametros = self._filtro_periodo('''
            SELECT estado_actual, COUNT(*) AS cantidad FROM remito WHERE 1 = 1
        ''', desde, hasta)
        return self._consultar_todos(sql + ' GROUP BY estado_actual', parametros, cx)

    def reporte_por_sede_origen(self, desde=None, hasta=None, cx=None):
        """Reporte 3: envíos finalizados, exitosos y con problemas por sede de origen."""
        sql, parametros = self._filtro_periodo('''
            SELECT s.id_sede, s.nombre AS sede_origen,
                   COUNT(*) AS finalizados,
                   SUM(r.estado_actual = 'RECIBIDO_CONFORME') AS exitosos,
                   SUM(r.estado_actual = 'RECIBIDO_CON_INCIDENCIAS') AS con_incidencias,
                   SUM(r.estado_actual = 'EXTRAVIADO') AS extraviados
            FROM remito r JOIN sede s ON s.id_sede = r.id_sede_origen
            WHERE r.estado_actual IN (?, ?, ?)
        ''', desde, hasta, list(ESTADOS_FINALIZADOS), alias='r.')
        return self._consultar_todos(sql + ' GROUP BY s.id_sede ORDER BY s.nombre', parametros, cx)

    def reporte_movimiento(self, desde=None, hasta=None, cx=None):
        """Reporte 4: envíos por par de sedes y tiempo promedio de tránsito.

        El tiempo de tránsito se calcula con el historial de estados (de
        DESPACHADO a ARRIBADO), que es el registro de la trazabilidad.
        """
        sql, parametros = self._filtro_periodo('''
            WITH tiempos AS (
                SELECT h.id_remito,
                       MAX(CASE WHEN h.estado_nuevo = 'DESPACHADO' THEN h.fecha_hora END) AS despacho,
                       MAX(CASE WHEN h.estado_nuevo = 'ARRIBADO' THEN h.fecha_hora END) AS arribo
                FROM historial_estado_remito h GROUP BY h.id_remito
            ),
            cantidades AS (
                SELECT id_remito, COUNT(*) AS cantidad FROM detalle_remito GROUP BY id_remito
            )
            SELECT r.id_sede_origen, so.nombre AS sede_origen, r.id_sede_destino, sd.nombre AS sede_destino,
                   COUNT(*) AS remitos,
                   SUM(r.tipo = 'ENVIO') AS envios,
                   SUM(r.tipo = 'RETORNO') AS retornos,
                   SUM(COALESCE(c.cantidad, 0)) AS ejemplares,
                   SUM(t.arribo IS NOT NULL) AS remitos_arribados,
                   ROUND(AVG((julianday(t.arribo) - julianday(t.despacho)) * 24), 2) AS horas_promedio_transito
            FROM remito r
            JOIN sede so ON so.id_sede = r.id_sede_origen
            JOIN sede sd ON sd.id_sede = r.id_sede_destino
            LEFT JOIN tiempos t ON t.id_remito = r.id_remito
            LEFT JOIN cantidades c ON c.id_remito = r.id_remito
            WHERE r.fecha_despacho IS NOT NULL
        ''', desde, hasta, alias='r.')
        sql += ' GROUP BY r.id_sede_origen, r.id_sede_destino ORDER BY remitos DESC, so.nombre'
        return self._consultar_todos(sql, parametros, cx)

    @staticmethod
    def _filtro_periodo(sql, desde, hasta, parametros=None, alias=''):
        parametros = list(parametros or [])
        if desde:
            sql += f' AND {alias}fecha_emision >= ?'
            parametros.append(desde)
        if hasta:
            sql += f" AND {alias}fecha_emision < date(?, '+1 day')"
            parametros.append(hasta)
        return sql, parametros


class DetalleRemitoDAO(SQLiteDAO):
    """Tabla intermedia con datos propios: entidad con DAO propio (§13.10)."""

    tabla = 'detalle_remito'
    clave = 'id_detalle'
    columnas_actualizables = ('estado_recepcion', 'observaciones')

    def crear(self, datos, cx=None):
        return self._insertar('''
            INSERT INTO detalle_remito (id_remito, id_ejemplar, id_prestamo) VALUES (?, ?, ?)
        ''', (datos['id_remito'], datos['id_ejemplar'], datos['id_prestamo']), cx)

    def listar(self, cx=None, id_remito=None):
        return self._consultar_todos('''
            SELECT d.*, e.codigo_inventario, e.estado_circulacion, e.estado_fisico, l.titulo,
                   p.nro_prestamo, p.estado AS estado_prestamo
            FROM detalle_remito d
            JOIN ejemplar e ON e.id_ejemplar = d.id_ejemplar
            JOIN libro l ON l.id_libro = e.id_libro
            JOIN prestamo p ON p.id_prestamo = d.id_prestamo
            WHERE d.id_remito = ? ORDER BY d.id_detalle
        ''', (id_remito,), cx)

    def actualizar(self, id_detalle, datos, cx=None):
        return self._actualizar_campos(id_detalle, datos, cx)

    def ejemplar_en_remito_abierto(self, id_ejemplar, cx=None):
        return self._consultar_uno('''
            SELECT r.nro_remito FROM detalle_remito d JOIN remito r ON r.id_remito = d.id_remito
            WHERE d.id_ejemplar = ? AND r.estado_actual IN (?, ?, ?, ?)
        ''', (id_ejemplar, *ESTADOS_ABIERTOS), cx)

    def reporte_incidencias(self, desde=None, hasta=None, cx=None):
        """Reporte 3: resultado de la revisión de recepción por ejemplar."""
        sql = '''
            SELECT d.estado_recepcion, COUNT(*) AS cantidad
            FROM detalle_remito d JOIN remito r ON r.id_remito = d.id_remito
            WHERE d.estado_recepcion IS NOT NULL
        '''
        sql, parametros = RemitoDAO._filtro_periodo(sql, desde, hasta, alias='r.')
        return self._consultar_todos(sql + ' GROUP BY d.estado_recepcion', parametros, cx)


class HistorialEstadoRemitoDAO(SQLiteDAO):
    """Trazabilidad del remito: solo inserción (los triggers impiden modificarlo)."""

    tabla = 'historial_estado_remito'
    clave = 'id_historial'

    def crear(self, datos, cx=None):
        return self._insertar('''
            INSERT INTO historial_estado_remito (id_remito, estado_anterior, estado_nuevo, fecha_hora,
                                                 id_sede, id_empleado, observacion)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (datos['id_remito'], datos.get('estado_anterior'), datos['estado_nuevo'], datos['fecha_hora'],
              datos['id_sede'], datos['id_empleado'], datos.get('observacion')), cx)

    def listar(self, cx=None, id_remito=None):
        return self._consultar_todos('''
            SELECT h.*, s.nombre AS sede, e.nombre || ' ' || e.apellido AS empleado
            FROM historial_estado_remito h
            JOIN sede s ON s.id_sede = h.id_sede
            JOIN empleado e ON e.id_empleado = h.id_empleado
            WHERE h.id_remito = ? ORDER BY h.id_historial
        ''', (id_remito,), cx)
