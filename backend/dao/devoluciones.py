from dao.base import SQLiteDAO


class DevolucionDAO(SQLiteDAO):
    tabla = 'devolucion'
    clave = 'id_devolucion'

    def crear(self, datos, cx=None):
        return self._insertar('''
            INSERT INTO devolucion (id_prestamo, id_sede_recepcion, id_empleado, fecha_hora,
                                    estado_fisico_devuelto, dias_atraso, observaciones)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (datos['id_prestamo'], datos['id_sede_recepcion'], datos['id_empleado'], datos['fecha_hora'],
              datos['estado_fisico_devuelto'], datos['dias_atraso'], datos.get('observaciones')), cx)

    def listar(self, cx=None, id_sede=None):
        sql = '''
            SELECT d.*, p.nro_prestamo, s.nombre AS sede_recepcion FROM devolucion d
            JOIN prestamo p ON p.id_prestamo = d.id_prestamo
            JOIN sede s ON s.id_sede = d.id_sede_recepcion
        '''
        if id_sede:
            return self._consultar_todos(sql + ' WHERE d.id_sede_recepcion = ? ORDER BY d.fecha_hora DESC',
                                         (id_sede,), cx)
        return self._consultar_todos(sql + ' ORDER BY d.fecha_hora DESC', (), cx)

    def obtener_por_prestamo(self, id_prestamo, cx=None):
        return self._consultar_uno('''
            SELECT d.*, s.nombre AS sede_recepcion FROM devolucion d
            JOIN sede s ON s.id_sede = d.id_sede_recepcion WHERE d.id_prestamo = ?
        ''', (id_prestamo,), cx)


class MultaDAO(SQLiteDAO):
    tabla = 'multa'
    clave = 'id_multa'
    columnas_actualizables = ('estado', 'fecha_pago')

    # QA-24: se guarda monto_centavos (entero) y se expone monto en pesos.
    _SELECT = '''
        SELECT m.id_multa, m.id_prestamo, m.motivo, m.monto_centavos / 100.0 AS monto, m.monto_centavos,
               m.fecha_generacion, m.estado, m.fecha_pago,
               p.nro_prestamo, p.id_socio, so.nro_socio, so.nombre || ' ' || so.apellido AS socio, l.titulo
        FROM multa m
        JOIN prestamo p ON p.id_prestamo = m.id_prestamo
        JOIN socio so ON so.id_socio = p.id_socio
        JOIN ejemplar e ON e.id_ejemplar = p.id_ejemplar
        JOIN libro l ON l.id_libro = e.id_libro
    '''

    def crear(self, datos, cx=None):
        return self._insertar('''
            INSERT INTO multa (id_prestamo, motivo, monto_centavos, fecha_generacion, estado)
            VALUES (?, ?, ?, ?, 'PENDIENTE')
        ''', (datos['id_prestamo'], datos['motivo'], datos['monto_centavos'], datos['fecha_generacion']), cx)

    def pagar_si_pendiente(self, id_multa, fecha, cx=None):
        """QA-01: actualización condicional y atómica. Devuelve 1 si la pagó
        y 0 si ya no estaba pendiente (otro pedido se adelantó)."""
        return self._ejecutar('''
            UPDATE multa SET estado = 'PAGADA', fecha_pago = ?
            WHERE id_multa = ? AND estado = 'PENDIENTE'
        ''', (fecha, id_multa), cx)

    def obtener_por_id(self, id_multa, cx=None):
        return self._consultar_uno(self._SELECT + ' WHERE m.id_multa = ?', (id_multa,), cx)

    def listar(self, cx=None, id_socio=None, estado=None, id_prestamo=None):
        sql = self._SELECT + ' WHERE 1 = 1'
        parametros = []
        if id_socio:
            sql += ' AND p.id_socio = ?'
            parametros.append(id_socio)
        if estado:
            sql += ' AND m.estado = ?'
            parametros.append(estado)
        if id_prestamo:
            sql += ' AND m.id_prestamo = ?'
            parametros.append(id_prestamo)
        return self._consultar_todos(sql + ' ORDER BY m.id_multa DESC', parametros, cx)

    def actualizar(self, id_multa, datos, cx=None):
        return self._actualizar_campos(id_multa, datos, cx)

    def reporte_por_socio(self, cx=None):
        """Reporte 2: multas acumuladas por socio (las anuladas no cuentan)."""
        return self._consultar_todos('''
            SELECT so.id_socio, so.nro_socio, so.nombre || ' ' || so.apellido AS socio, so.estado,
                   COUNT(m.id_multa) AS cantidad,
                   SUM(m.monto_centavos) / 100.0 AS total,
                   SUM(CASE WHEN m.estado = 'PENDIENTE' THEN m.monto_centavos ELSE 0 END) / 100.0 AS pendiente,
                   SUM(CASE WHEN m.estado = 'PAGADA' THEN m.monto_centavos ELSE 0 END) / 100.0 AS pagado
            FROM multa m
            JOIN prestamo p ON p.id_prestamo = m.id_prestamo
            JOIN socio so ON so.id_socio = p.id_socio
            WHERE m.estado <> 'ANULADA'
            GROUP BY so.id_socio
            ORDER BY pendiente DESC, total DESC
        ''', (), cx)
