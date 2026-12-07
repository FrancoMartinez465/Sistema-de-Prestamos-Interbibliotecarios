from dao.base import SQLiteDAO


class SedeDAO(SQLiteDAO):
    tabla = 'sede'
    clave = 'id_sede'
    columnas_actualizables = ('nombre', 'calle', 'numero', 'localidad', 'provincia', 'codigo_postal',
                              'telefono', 'email', 'estado', 'fecha_baja', 'motivo_baja')

    def crear(self, datos, cx=None):
        return self._insertar('''
            INSERT INTO sede (nombre, calle, numero, localidad, provincia, codigo_postal,
                              telefono, email, estado, fecha_alta)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVA', ?)
        ''', (datos['nombre'], datos['calle'], datos['numero'], datos['localidad'], datos['provincia'],
              datos.get('codigo_postal'), datos['telefono'], datos['email'], datos['fecha_alta']), cx)

    def listar(self, cx=None, estado=None):
        if estado:
            return self._consultar_todos('SELECT * FROM sede WHERE estado = ? ORDER BY nombre', (estado,), cx)
        return self._consultar_todos('SELECT * FROM sede ORDER BY nombre', (), cx)

    def actualizar(self, id_sede, datos, cx=None):
        return self._actualizar_campos(id_sede, datos, cx)

    def dar_de_baja(self, id_sede, fecha, motivo, cx=None):
        return self._ejecutar('''
            UPDATE sede SET estado = 'BAJA', fecha_baja = ?, motivo_baja = ? WHERE id_sede = ?
        ''', (fecha, motivo, id_sede), cx)


class HorarioSedeDAO(SQLiteDAO):
    tabla = 'horario_sede'
    clave = 'id_horario'

    def crear(self, datos, cx=None):
        return self._insertar('''
            INSERT INTO horario_sede (id_sede, dia_semana, hora_apertura, hora_cierre)
            VALUES (?, ?, ?, ?)
        ''', (datos['id_sede'], datos['dia_semana'], datos['hora_apertura'], datos['hora_cierre']), cx)

    def listar(self, cx=None, id_sede=None):
        return self._consultar_todos('''
            SELECT * FROM horario_sede WHERE id_sede = ?
            ORDER BY CASE dia_semana WHEN 'LUN' THEN 1 WHEN 'MAR' THEN 2 WHEN 'MIE' THEN 3
                     WHEN 'JUE' THEN 4 WHEN 'VIE' THEN 5 WHEN 'SAB' THEN 6 ELSE 7 END, hora_apertura
        ''', (id_sede,), cx)

    def superpuesto(self, id_sede, dia_semana, apertura, cierre, cx=None):
        """QA-18: otra franja del mismo día que se cruce con [apertura, cierre)."""
        return self._consultar_uno('''
            SELECT * FROM horario_sede
            WHERE id_sede = ? AND dia_semana = ? AND hora_apertura < ? AND hora_cierre > ?
        ''', (id_sede, dia_semana, cierre, apertura), cx)

    def eliminar(self, id_horario, cx=None):
        return self._ejecutar('DELETE FROM horario_sede WHERE id_horario = ?', (id_horario,), cx)
