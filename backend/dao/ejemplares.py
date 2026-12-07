from dao.base import ESCAPE_LIKE, SQLiteDAO, patron_like


class EjemplarDAO(SQLiteDAO):
    tabla = 'ejemplar'
    clave = 'id_ejemplar'
    columnas_actualizables = ('estado_circulacion', 'estado_fisico', 'id_sede_actual', 'fecha_baja')

    _SELECT = '''
        SELECT e.*, l.titulo, l.isbn, sp.nombre AS sede_propietaria, sa.nombre AS sede_actual,
               sp.estado AS estado_sede_propietaria
        FROM ejemplar e
        JOIN libro l ON l.id_libro = e.id_libro
        JOIN sede sp ON sp.id_sede = e.id_sede_propietaria
        JOIN sede sa ON sa.id_sede = e.id_sede_actual
    '''

    def crear(self, datos, cx=None):
        return self._insertar('''
            INSERT INTO ejemplar (codigo_inventario, id_libro, id_sede_propietaria, id_sede_actual,
                                  estado_circulacion, estado_fisico, fecha_ingreso)
            VALUES (?, ?, ?, ?, 'DISPONIBLE', ?, ?)
        ''', (datos['codigo_inventario'], datos['id_libro'], datos['id_sede_propietaria'],
              datos['id_sede_propietaria'], datos.get('estado_fisico', 'BUENO'), datos['fecha_ingreso']), cx)

    def obtener_por_id(self, id_ejemplar, cx=None):
        return self._consultar_uno(self._SELECT + ' WHERE e.id_ejemplar = ?', (id_ejemplar,), cx)

    def listar(self, cx=None, id_libro=None, id_sede=None, estado=None, texto=None):
        sql = self._SELECT + ' WHERE 1 = 1'
        parametros = []
        if id_libro:
            sql += ' AND e.id_libro = ?'
            parametros.append(id_libro)
        if id_sede:
            sql += ' AND (e.id_sede_propietaria = ? OR e.id_sede_actual = ?)'
            parametros += [id_sede, id_sede]
        if estado:
            sql += ' AND e.estado_circulacion = ?'
            parametros.append(estado)
        if texto:
            sql += f' AND (e.codigo_inventario LIKE ? {ESCAPE_LIKE} OR l.titulo LIKE ? {ESCAPE_LIKE})'
            parametros += [patron_like(texto)] * 2
        return self._consultar_todos(sql + ' ORDER BY l.titulo, e.codigo_inventario', parametros, cx)

    def actualizar(self, id_ejemplar, datos, cx=None):
        return self._actualizar_campos(id_ejemplar, datos, cx)

    def contar_fuera_de_lugar(self, id_sede, cx=None):
        """QA-04: ejemplares que quedarían sin salida si la sede se da de baja:
        los ajenos que están en ella y los propios que están en otra sede."""
        fila = self._consultar_uno('''
            SELECT
              SUM(id_sede_actual = :sede AND id_sede_propietaria <> :sede) AS ajenos_en_sede,
              SUM(id_sede_propietaria = :sede AND id_sede_actual <> :sede) AS propios_fuera
            FROM ejemplar WHERE estado_circulacion NOT IN ('BAJA', 'EXTRAVIADO')
        ''', {'sede': id_sede}, cx)
        return fila['ajenos_en_sede'] or 0, fila['propios_fuera'] or 0

    def buscar_disponible(self, id_libro, id_sede_preferida=None, cx=None):
        """Primer ejemplar disponible del libro, en su sede propietaria y con la
        sede activa. Se prefiere la sede indicada (la de retiro del socio)."""
        return self._consultar_uno('''
            SELECT e.* FROM ejemplar e JOIN sede s ON s.id_sede = e.id_sede_propietaria
            WHERE e.id_libro = ? AND e.estado_circulacion = 'DISPONIBLE'
              AND e.id_sede_actual = e.id_sede_propietaria AND s.estado = 'ACTIVA'
            ORDER BY (e.id_sede_propietaria = ?) DESC, e.id_ejemplar
            LIMIT 1
        ''', (id_libro, id_sede_preferida or 0), cx)

    def disponibilidad(self, id_libro=None, id_sede=None, cx=None):
        """Consulta de disponibilidad: ejemplares por libro y sede propietaria."""
        sql = '''
            SELECT l.id_libro, l.titulo, l.isbn, s.id_sede, s.nombre AS sede, s.estado AS estado_sede,
                   COUNT(*) AS total,
                   SUM(e.estado_circulacion = 'DISPONIBLE' AND e.id_sede_actual = e.id_sede_propietaria
                       AND s.estado = 'ACTIVA') AS disponibles,
                   SUM(e.estado_circulacion = 'PRESTADO') AS prestados,
                   SUM(e.estado_circulacion = 'RESERVADO') AS reservados,
                   SUM(e.estado_circulacion IN ('EN_TRANSITO', 'EN_SEDE_DESTINO', 'PENDIENTE_RETORNO',
                                                'EN_TRANSITO_RETORNO')) AS fuera_de_sede,
                   SUM(e.estado_circulacion IN ('EN_REPARACION', 'EXTRAVIADO')) AS no_utilizables
            FROM ejemplar e
            JOIN libro l ON l.id_libro = e.id_libro
            JOIN sede s ON s.id_sede = e.id_sede_propietaria
            WHERE e.estado_circulacion <> 'BAJA'
        '''
        parametros = []
        if id_libro:
            sql += ' AND e.id_libro = ?'
            parametros.append(id_libro)
        if id_sede:
            sql += ' AND e.id_sede_propietaria = ?'
            parametros.append(id_sede)
        sql += ' GROUP BY l.id_libro, s.id_sede ORDER BY l.titulo, s.nombre'
        return self._consultar_todos(sql, parametros, cx)


class HistorialEstadoEjemplarDAO(SQLiteDAO):
    tabla = 'historial_estado_ejemplar'
    clave = 'id_historial'

    def crear(self, datos, cx=None):
        return self._insertar('''
            INSERT INTO historial_estado_ejemplar (id_ejemplar, estado_anterior, estado_nuevo,
                                                   fecha_hora, id_sede, id_empleado, motivo)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (datos['id_ejemplar'], datos.get('estado_anterior'), datos['estado_nuevo'], datos['fecha_hora'],
              datos['id_sede'], datos.get('id_empleado'), datos.get('motivo')), cx)

    def listar(self, cx=None, id_ejemplar=None):
        return self._consultar_todos('''
            SELECT h.*, s.nombre AS sede, e.nombre || ' ' || e.apellido AS empleado
            FROM historial_estado_ejemplar h
            JOIN sede s ON s.id_sede = h.id_sede
            LEFT JOIN empleado e ON e.id_empleado = h.id_empleado
            WHERE h.id_ejemplar = ? ORDER BY h.id_historial
        ''', (id_ejemplar,), cx)
