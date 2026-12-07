from datetime import date

from dao.base import ESCAPE_LIKE, SQLiteDAO, patron_like


class SocioDAO(SQLiteDAO):
    tabla = 'socio'
    clave = 'id_socio'
    columnas_actualizables = ('tipo_documento', 'nro_documento', 'nombre', 'apellido', 'email',
                              'telefono', 'domicilio', 'fecha_nacimiento', 'id_sede_alta', 'estado')

    def crear(self, datos, cx=None):
        return self._insertar('''
            INSERT INTO socio (nro_socio, tipo_documento, nro_documento, nombre, apellido, email,
                               telefono, domicilio, fecha_nacimiento, id_sede_alta, fecha_alta, estado)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'HABILITADO')
        ''', (datos['nro_socio'], datos['tipo_documento'], datos['nro_documento'], datos['nombre'],
              datos['apellido'], datos['email'], datos.get('telefono'), datos.get('domicilio'),
              datos.get('fecha_nacimiento'), datos['id_sede_alta'], datos['fecha_alta']), cx)

    def obtener_por_id(self, id_socio, cx=None):
        return self._consultar_uno('''
            SELECT so.*, se.nombre AS sede_alta FROM socio so
            JOIN sede se ON se.id_sede = so.id_sede_alta WHERE so.id_socio = ?
        ''', (id_socio,), cx)

    def listar(self, cx=None, texto=None, estado=None, fecha=None):
        """estado_efectivo se calcula con las sanciones vigentes a la fecha: es
        la misma regla que aplica reglas.exigir_socio_habilitado (QA-21)."""
        sql = '''
            SELECT so.*, se.nombre AS sede_alta,
                   CASE WHEN so.estado = 'BAJA' THEN 'BAJA'
                        WHEN EXISTS (SELECT 1 FROM inhabilitacion_socio i
                                     WHERE i.id_socio = so.id_socio AND i.fecha_levantamiento IS NULL
                                       AND i.fecha_desde <= :fecha
                                       AND (i.fecha_hasta IS NULL OR i.fecha_hasta >= :fecha))
                        THEN 'INHABILITADO' ELSE 'HABILITADO' END AS estado_efectivo
            FROM socio so JOIN sede se ON se.id_sede = so.id_sede_alta
        '''
        parametros = {'fecha': fecha or date.today().isoformat()}
        condiciones = []
        if texto:
            condiciones.append(f'''(nombre LIKE :texto {ESCAPE_LIKE} OR apellido LIKE :texto {ESCAPE_LIKE}
                OR nro_documento LIKE :texto {ESCAPE_LIKE} OR nro_socio LIKE :texto {ESCAPE_LIKE}
                OR email LIKE :texto {ESCAPE_LIKE})''')
            parametros['texto'] = patron_like(texto)
        if estado:
            condiciones.append('estado_efectivo = :estado')
            parametros['estado'] = estado
        sql = f'SELECT * FROM ({sql}) WHERE ' + (' AND '.join(condiciones) or '1 = 1')
        return self._consultar_todos(sql + ' ORDER BY apellido, nombre', parametros, cx)

    def actualizar(self, id_socio, datos, cx=None):
        return self._actualizar_campos(id_socio, datos, cx)

    def siguiente_numero(self, cx=None):
        return self._siguiente_numero('S', cx)

    def rehabilitar_sin_sancion_vigente(self, fecha, cx=None):
        """Socios INHABILITADOS cuyas sanciones ya terminaron vuelven a HABILITADO."""
        return self._ejecutar('''
            UPDATE socio SET estado = 'HABILITADO'
            WHERE estado = 'INHABILITADO' AND NOT EXISTS (
                SELECT 1 FROM inhabilitacion_socio i
                WHERE i.id_socio = socio.id_socio AND i.fecha_levantamiento IS NULL
                  AND i.fecha_desde <= ? AND (i.fecha_hasta IS NULL OR i.fecha_hasta >= ?))
        ''', (fecha, fecha), cx)


class InhabilitacionSocioDAO(SQLiteDAO):
    tabla = 'inhabilitacion_socio'
    clave = 'id_inhabilitacion'

    def crear(self, datos, cx=None):
        return self._insertar('''
            INSERT INTO inhabilitacion_socio (id_socio, id_prestamo, motivo, fecha_desde, fecha_hasta, observaciones)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (datos['id_socio'], datos.get('id_prestamo'), datos['motivo'], datos['fecha_desde'],
              datos.get('fecha_hasta'), datos.get('observaciones')), cx)

    def listar(self, cx=None, id_socio=None):
        return self._consultar_todos('''
            SELECT * FROM inhabilitacion_socio WHERE id_socio = ? ORDER BY fecha_desde DESC
        ''', (id_socio,), cx)

    def obtener_vigente(self, id_socio, fecha, cx=None):
        return self._consultar_uno('''
            SELECT * FROM inhabilitacion_socio
            WHERE id_socio = ? AND fecha_levantamiento IS NULL
              AND fecha_desde <= ? AND (fecha_hasta IS NULL OR fecha_hasta >= ?)
            ORDER BY fecha_hasta IS NULL DESC, fecha_hasta DESC LIMIT 1
        ''', (id_socio, fecha, fecha), cx)

    def levantar_vigentes(self, id_socio, fecha, cx=None):
        """Rehabilitación: registra cuándo se levantaron las sanciones que no
        terminaron. Se conserva el período original para la trazabilidad."""
        return self._ejecutar('''
            UPDATE inhabilitacion_socio SET fecha_levantamiento = ?
            WHERE id_socio = ? AND fecha_levantamiento IS NULL
              AND (fecha_hasta IS NULL OR fecha_hasta >= ?)
        ''', (fecha, id_socio, fecha), cx)
