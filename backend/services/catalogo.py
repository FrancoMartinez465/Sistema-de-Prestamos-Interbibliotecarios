"""Proceso 3 (parte 1): catálogo de libros, autores, editoriales y categorías."""
import re

import reloj
from database.conexion import transaccion
from excepciones import DatosInvalidos
from services import reglas
from services import validaciones as v


def normalizar_isbn(datos):
    """Quita guiones y espacios para que el control de duplicados no dependa
    del formato con que se escribió el ISBN."""
    isbn = re.sub(r'[\s-]', '', v.texto(datos, 'isbn')).upper()
    if not re.fullmatch(r'\d{9}[\dX]|\d{13}', isbn):
        raise DatosInvalidos('ISBN_INVALIDO', 'El ISBN debe tener 10 o 13 dígitos')
    return isbn


class CatalogoService:
    def __init__(self, db_path, editorial_dao, categoria_dao, autor_dao, libro_dao):
        self.db_path = db_path
        self.editorial_dao = editorial_dao
        self.categoria_dao = categoria_dao
        self.autor_dao = autor_dao
        self.libro_dao = libro_dao

    # ---------------------------------------------------------- editoriales
    def listar_editoriales(self):
        return self.editorial_dao.listar()

    def crear_editorial(self, datos):
        id_editorial = self.editorial_dao.crear({'nombre': v.texto(datos, 'nombre'),
                                                 'pais': v.texto(datos, 'pais', obligatorio=False)})
        return self.editorial_dao.obtener_por_id(id_editorial)

    def actualizar_editorial(self, id_editorial, datos):
        reglas.obtener_o_error(self.editorial_dao, id_editorial, 'editorial')
        cambios = {c: v.texto(datos, c, obligatorio=(c == 'nombre')) for c in ('nombre', 'pais') if c in datos}
        self.editorial_dao.actualizar(id_editorial, cambios)
        return self.editorial_dao.obtener_por_id(id_editorial)

    # ----------------------------------------------------------- categorías
    def listar_categorias(self):
        return self.categoria_dao.listar()

    def crear_categoria(self, datos):
        id_categoria = self.categoria_dao.crear({
            'nombre': v.texto(datos, 'nombre'),
            'descripcion': v.texto(datos, 'descripcion', obligatorio=False)})
        return self.categoria_dao.obtener_por_id(id_categoria)

    def actualizar_categoria(self, id_categoria, datos):
        reglas.obtener_o_error(self.categoria_dao, id_categoria, 'categoria')
        cambios = {c: v.texto(datos, c, obligatorio=(c == 'nombre'))
                   for c in ('nombre', 'descripcion') if c in datos}
        self.categoria_dao.actualizar(id_categoria, cambios)
        return self.categoria_dao.obtener_por_id(id_categoria)

    # --------------------------------------------------------------- autores
    def listar_autores(self):
        return self.autor_dao.listar()

    def crear_autor(self, datos):
        id_autor = self.autor_dao.crear({
            'nombre': v.texto(datos, 'nombre'),
            'apellido': v.texto(datos, 'apellido'),
            'nacionalidad': v.texto(datos, 'nacionalidad', obligatorio=False)})
        return self.autor_dao.obtener_por_id(id_autor)

    def actualizar_autor(self, id_autor, datos):
        reglas.obtener_o_error(self.autor_dao, id_autor, 'autor')
        cambios = {c: v.texto(datos, c, obligatorio=(c != 'nacionalidad'))
                   for c in ('nombre', 'apellido', 'nacionalidad') if c in datos}
        self.autor_dao.actualizar(id_autor, cambios)
        return self.autor_dao.obtener_por_id(id_autor)

    # ---------------------------------------------------------------- libros
    def listar_libros(self, filtros):
        return self.libro_dao.listar(texto=v.texto(filtros, 'texto', obligatorio=False),
                                     id_categoria=v.entero(filtros, 'id_categoria', obligatorio=False))

    def obtener_libro(self, id_libro):
        libro = reglas.obtener_o_error(self.libro_dao, id_libro, 'libro')
        libro['autores'] = self.libro_dao.obtener_autores(id_libro)
        return libro

    def _datos_libro(self, datos, parcial=False):
        campos = {
            'isbn': lambda: normalizar_isbn(datos),
            'titulo': lambda: v.texto(datos, 'titulo'),
            'subtitulo': lambda: v.texto(datos, 'subtitulo', obligatorio=False),
            'id_editorial': lambda: v.entero(datos, 'id_editorial'),
            'id_categoria': lambda: v.entero(datos, 'id_categoria'),
            'anio_edicion': lambda: v.entero(datos, 'anio_edicion', obligatorio=False, minimo=1450,
                                             maximo=reloj.hoy().year),  # QA-19
            'nro_edicion': lambda: v.entero(datos, 'nro_edicion', obligatorio=False, minimo=1),
            'idioma': lambda: v.texto(datos, 'idioma', obligatorio=False),
            'cantidad_paginas': lambda: v.entero(datos, 'cantidad_paginas', obligatorio=False, minimo=1),
        }
        return {c: leer() for c, leer in campos.items() if not parcial or c in datos}

    def crear_libro(self, datos):
        libro = self._datos_libro(datos)
        autores = v.lista_enteros(datos, 'autores')
        with transaccion(self.db_path) as cx:
            id_libro = self.libro_dao.crear(libro, cx)
            for id_autor in autores:
                self.libro_dao.agregar_autor(id_libro, id_autor, cx)
        return self.obtener_libro(id_libro)

    def actualizar_libro(self, id_libro, datos):
        cambios = self._datos_libro(datos, parcial=True)
        autores = v.lista_enteros(datos, 'autores') if 'autores' in datos else None
        with transaccion(self.db_path) as cx:
            reglas.obtener_o_error(self.libro_dao, id_libro, 'libro', cx)
            self.libro_dao.actualizar(id_libro, cambios, cx)
            if autores is not None:
                self.libro_dao.quitar_autores(id_libro, cx)
                for id_autor in autores:
                    self.libro_dao.agregar_autor(id_libro, id_autor, cx)
        return self.obtener_libro(id_libro)
