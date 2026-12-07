from dao.base import ESCAPE_LIKE, SQLiteDAO, patron_like

ESTADOS_ABIERTOS = ('SOLICITADO', 'EN_PREPARACION', 'EN_TRANSITO', 'LISTO_PARA_RETIRO', 'ACTIVO', 'VENCIDO')
_MARCAS = ', '.join('?' * len(ESTADOS_ABIERTOS))


class PrestamoDAO(SQLiteDAO):
    tabla = 'prestamo'
    clave = 'id_prestamo'
    columnas_actualizables = ('estado', 'fecha_entrega_socio', 'fecha_vencimiento', 'cantidad_renovaciones')

    _SELECT = '''
        SELECT p.*, so.nro_socio, so.nombre || ' ' || so.apellido AS socio,
               e.codigo_inventario, l.id_libro, l.titulo,
               sor.nombre AS sede_origen, sde.nombre AS sede_destino
        FROM prestamo p
        JOIN socio so ON so.id_socio = p.id_socio
        JOIN ejemplar e ON e.id_ejemplar = p.id_ejemplar
        JOIN libro l ON l.id_libro = e.id_libro
        JOIN sede sor ON sor.id_sede = p.id_sede_origen
        JOIN sede sde ON sde.id_sede = p.id_sede_destino
    '''

    def crear(self, datos, cx=None):
        return self._insertar('''
            INSERT INTO prestamo (nro_prestamo, tipo, id_socio, id_ejemplar, id_sede_origen, id_sede_destino,
                                  id_reserva, id_empleado, fecha_solicitud, estado)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'SOLICITADO')
        ''', (datos['nro_prestamo'], datos['tipo'], datos['id_socio'], datos['id_ejemplar'],
              datos['id_sede_origen'], datos['id_sede_destino'], datos.get('id_reserva'),
              datos['id_empleado'], datos['fecha_solicitud']), cx)

    def obtener_por_id(self, id_prestamo, cx=None):
        return self._consultar_uno(self._SELECT + ' WHERE p.id_prestamo = ?', (id_prestamo,), cx)

    def listar(self, cx=None, estado=None, tipo=None, id_socio=None, id_sede=None, texto=None):
        sql = self._SELECT + ' WHERE 1 = 1'
        parametros = []
        if estado == 'ABIERTOS':
            sql += f' AND p.estado IN ({_MARCAS})'
            parametros += ESTADOS_ABIERTOS
        elif estado:
            sql += ' AND p.estado = ?'
            parametros.append(estado)
        if tipo:
            sql += ' AND p.tipo = ?'
            parametros.append(tipo)
        if id_socio:
            sql += ' AND p.id_socio = ?'
            parametros.append(id_socio)
        if id_sede:
            sql += ' AND (p.id_sede_origen = ? OR p.id_sede_destino = ?)'
            parametros += [id_sede, id_sede]
        if texto:
            sql += (f' AND (p.nro_prestamo LIKE ? {ESCAPE_LIKE} OR l.titulo LIKE ? {ESCAPE_LIKE}'
                    f' OR so.apellido LIKE ? {ESCAPE_LIKE} OR so.nro_socio LIKE ? {ESCAPE_LIKE})')
            parametros += [patron_like(texto)] * 4
        return self._consultar_todos(sql + ' ORDER BY p.id_prestamo DESC', parametros, cx)

    def actualizar(self, id_prestamo, datos, cx=None):
        return self._actualizar_campos(id_prestamo, datos, cx)

    def siguiente_numero(self, cx=None):
        return self._siguiente_numero('P', cx)

    def contar_abiertos_por_sede(self, id_sede, cx=None):
        fila = self._consultar_uno(f'''
            SELECT COUNT(*) AS cantidad FROM prestamo
            WHERE (id_sede_origen = ? OR id_sede_destino = ?) AND estado IN ({_MARCAS})
        ''', (id_sede, id_sede, *ESTADOS_ABIERTOS), cx)
        return fila['cantidad']

    def ultimo_por_ejemplar(self, id_ejemplar, cx=None):
        return self._consultar_uno('''
            SELECT * FROM prestamo WHERE id_ejemplar = ? ORDER BY id_prestamo DESC LIMIT 1
        ''', (id_ejemplar,), cx)

    # ------------------------------------------------------------ vencimientos
    def activos_vencidos(self, fecha, cx=None):
        return self._consultar_todos('''
            SELECT * FROM prestamo WHERE estado = 'ACTIVO' AND fecha_vencimiento < ?
        ''', (fecha,), cx)

    def listos_sin_retirar(self, limite, cx=None):
        """QA-08: préstamos LISTO_PARA_RETIRO cuyo remito de envío se recibió
        antes del límite y el socio todavía no retiró."""
        return self._consultar_todos('''
            SELECT DISTINCT p.* FROM prestamo p
            JOIN detalle_remito d ON d.id_prestamo = p.id_prestamo
            JOIN remito r ON r.id_remito = d.id_remito AND r.tipo = 'ENVIO'
            WHERE p.estado = 'LISTO_PARA_RETIRO' AND r.fecha_recepcion < ?
        ''', (limite,), cx)

    def activos_por_vencer(self, desde, hasta, cx=None):
        return self._consultar_todos('''
            SELECT * FROM prestamo WHERE estado = 'ACTIVO' AND fecha_vencimiento BETWEEN ? AND ?
        ''', (desde, hasta), cx)

    # ------------------------------------------------ historial de lecturas (36)
    def historial_lecturas(self, id_socio, cx=None):
        return self._consultar_todos('''
            SELECT p.id_prestamo, p.nro_prestamo, l.titulo, l.isbn,
                   (SELECT GROUP_CONCAT(a.nombre || ' ' || a.apellido, ', ')
                    FROM libro_autor la JOIN autor a ON a.id_autor = la.id_autor
                    WHERE la.id_libro = l.id_libro) AS autores,
                   p.fecha_entrega_socio, d.fecha_hora AS fecha_devolucion
            FROM prestamo p
            JOIN ejemplar e ON e.id_ejemplar = p.id_ejemplar
            JOIN libro l ON l.id_libro = e.id_libro
            JOIN devolucion d ON d.id_prestamo = p.id_prestamo
            WHERE p.id_socio = ? AND p.estado = 'DEVUELTO'
            ORDER BY d.fecha_hora DESC
        ''', (id_socio,), cx)

    # ----------------------------------------------------------------- reportes
    def reporte_abiertos(self, id_sede=None, cx=None):
        """Reporte 1: préstamos que todavía no terminaron."""
        sql = self._SELECT + f' WHERE p.estado IN ({_MARCAS})'
        parametros = list(ESTADOS_ABIERTOS)
        if id_sede:
            sql += ' AND (p.id_sede_origen = ? OR p.id_sede_destino = ?)'
            parametros += [id_sede, id_sede]
        return self._consultar_todos(sql + ' ORDER BY p.fecha_solicitud', parametros, cx)

    def reporte_vencidos(self, fecha, id_sede=None, cx=None):
        """Reporte 2: préstamos vencidos o activos con la fecha pasada."""
        sql = self._SELECT + '''
            WHERE (p.estado = 'VENCIDO' OR (p.estado = 'ACTIVO' AND p.fecha_vencimiento < ?))
        '''
        parametros = [fecha]
        if id_sede:
            sql += ' AND p.id_sede_destino = ?'
            parametros.append(id_sede)
        sql = f'''
            SELECT v.*, CAST(julianday(?) - julianday(v.fecha_vencimiento) AS INTEGER) AS dias_atraso
            FROM ({sql}) v ORDER BY dias_atraso DESC
        '''
        return self._consultar_todos(sql, [fecha] + parametros, cx)
