from dao.base import ESCAPE_LIKE, SQLiteDAO, patron_like


class EditorialDAO(SQLiteDAO):
    tabla = 'editorial'
    clave = 'id_editorial'
    columnas_actualizables = ('nombre', 'pais')

    def crear(self, datos, cx=None):
        return self._insertar('INSERT INTO editorial (nombre, pais) VALUES (?, ?)',
                              (datos['nombre'], datos.get('pais')), cx)

    def listar(self, cx=None):
        return self._consultar_todos('SELECT * FROM editorial ORDER BY nombre', (), cx)

    def actualizar(self, id_editorial, datos, cx=None):
        return self._actualizar_campos(id_editorial, datos, cx)


class CategoriaDAO(SQLiteDAO):
    tabla = 'categoria'
    clave = 'id_categoria'
    columnas_actualizables = ('nombre', 'descripcion')

    def crear(self, datos, cx=None):
        return self._insertar('INSERT INTO categoria (nombre, descripcion) VALUES (?, ?)',
                              (datos['nombre'], datos.get('descripcion')), cx)

    def listar(self, cx=None):
        return self._consultar_todos('SELECT * FROM categoria ORDER BY nombre', (), cx)

    def actualizar(self, id_categoria, datos, cx=None):
        return self._actualizar_campos(id_categoria, datos, cx)


class AutorDAO(SQLiteDAO):
    tabla = 'autor'
    clave = 'id_autor'
    columnas_actualizables = ('nombre', 'apellido', 'nacionalidad')

    def crear(self, datos, cx=None):
        return self._insertar('INSERT INTO autor (nombre, apellido, nacionalidad) VALUES (?, ?, ?)',
                              (datos['nombre'], datos['apellido'], datos.get('nacionalidad')), cx)

    def listar(self, cx=None):
        return self._consultar_todos('SELECT * FROM autor ORDER BY apellido, nombre', (), cx)

    def actualizar(self, id_autor, datos, cx=None):
        return self._actualizar_campos(id_autor, datos, cx)


class LibroDAO(SQLiteDAO):
    """DAO de libros. La unión pura libro_autor se resuelve acá, en el DAO
    de una de las tablas principales (DAO_parte_2 §13.10)."""

    tabla = 'libro'
    clave = 'id_libro'
    columnas_actualizables = ('isbn', 'titulo', 'subtitulo', 'id_editorial', 'id_categoria',
                              'anio_edicion', 'nro_edicion', 'idioma', 'cantidad_paginas')

    _SELECT = '''
        SELECT l.*, ed.nombre AS editorial, ca.nombre AS categoria,
               (SELECT GROUP_CONCAT(a.nombre || ' ' || a.apellido, ', ')
                FROM libro_autor la JOIN autor a ON a.id_autor = la.id_autor
                WHERE la.id_libro = l.id_libro) AS autores_texto
        FROM libro l
        JOIN editorial ed ON ed.id_editorial = l.id_editorial
        JOIN categoria ca ON ca.id_categoria = l.id_categoria
    '''

    def crear(self, datos, cx=None):
        return self._insertar('''
            INSERT INTO libro (isbn, titulo, subtitulo, id_editorial, id_categoria,
                               anio_edicion, nro_edicion, idioma, cantidad_paginas)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (datos['isbn'], datos['titulo'], datos.get('subtitulo'), datos['id_editorial'],
              datos['id_categoria'], datos.get('anio_edicion'), datos.get('nro_edicion'),
              datos.get('idioma'), datos.get('cantidad_paginas')), cx)

    def obtener_por_id(self, id_libro, cx=None):
        return self._consultar_uno(self._SELECT + ' WHERE l.id_libro = ?', (id_libro,), cx)

    def listar(self, cx=None, texto=None, id_categoria=None):
        sql = self._SELECT + ' WHERE 1 = 1'
        parametros = []
        if texto:
            sql += f''' AND (l.titulo LIKE ? {ESCAPE_LIKE} OR l.isbn LIKE ? {ESCAPE_LIKE} OR EXISTS (
                        SELECT 1 FROM libro_autor la JOIN autor a ON a.id_autor = la.id_autor
                        WHERE la.id_libro = l.id_libro
                          AND (a.nombre || ' ' || a.apellido) LIKE ? {ESCAPE_LIKE}))'''
            parametros += [patron_like(texto)] * 3
        if id_categoria:
            sql += ' AND l.id_categoria = ?'
            parametros.append(id_categoria)
        return self._consultar_todos(sql + ' ORDER BY l.titulo', parametros, cx)

    def actualizar(self, id_libro, datos, cx=None):
        return self._actualizar_campos(id_libro, datos, cx)

    # -------------------------------------------------- relación con autores
    def agregar_autor(self, id_libro, id_autor, cx=None):
        return self._insertar('INSERT INTO libro_autor (id_libro, id_autor) VALUES (?, ?)',
                              (id_libro, id_autor), cx)

    def quitar_autores(self, id_libro, cx=None):
        return self._ejecutar('DELETE FROM libro_autor WHERE id_libro = ?', (id_libro,), cx)

    def obtener_autores(self, id_libro, cx=None):
        return self._consultar_todos('''
            SELECT a.* FROM autor a JOIN libro_autor la ON la.id_autor = a.id_autor
            WHERE la.id_libro = ? ORDER BY a.apellido, a.nombre
        ''', (id_libro,), cx)
