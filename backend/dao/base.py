"""Base de los DAO (Data Access Object).

Patrón DAO según DAO_parte_2 §13.10: cada DAO concentra el SQL de una
tabla y expone métodos simples (crear, obtener, listar, actualizar...),
de modo que el resto de la aplicación queda desacoplada del acceso a datos.

Dos agregados respecto del ejemplo PersonaDAO del material:
- `DAO` es una interfaz abstracta (ABC + @abstractmethod, material §09)
  para que los servicios dependan del contrato (decisión 19).
- Cada método acepta una conexión opcional `cx` (decisión 15, opción B):
  si llega, el DAO la usa sin confirmar y la transacción la cierra el
  servicio; si no llega, el DAO abre y cierra su propia conexión, como
  en el material.
"""
import sqlite3
from abc import ABC, abstractmethod
from contextlib import contextmanager

from database.conexion import abrir_conexion
from excepciones import DatosInvalidos, Duplicado, NoEncontrado

# Índices únicos de schema.sql y el dato que protegen, para los mensajes de error.
CAMPOS_DE_INDICES = {
    'ux_sede_nombre': 'sede.nombre',
    'ux_editorial_nombre': 'editorial.nombre',
    'ux_categoria_nombre': 'categoria.nombre',
    'ux_autor_nombre': 'autor.nombre, autor.apellido',
    'ux_usuario_username': 'usuario.username',
    'ux_prestamo_ejemplar_abierto': 'prestamo.id_ejemplar (préstamo abierto)',
}

# Las búsquedas usan LIKE ? ESCAPE '\' con este patrón (QA-20).
ESCAPE_LIKE = "ESCAPE '\\'"


def patron_like(texto):
    """'%' y '_' del usuario se buscan en forma literal, no como comodines."""
    escapado = texto.replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
    return f'%{escapado}%'


class DAO(ABC):
    """Contrato común de todos los DAO del sistema."""

    @abstractmethod
    def crear(self, datos, cx=None):
        """Inserta un registro y devuelve su identificador."""

    @abstractmethod
    def obtener_por_id(self, id_registro, cx=None):
        """Devuelve el registro como diccionario, o None si no existe."""

    @abstractmethod
    def listar(self, cx=None, **filtros):
        """Devuelve una lista de diccionarios."""


def traducir_error_integridad(error):
    """Convierte un sqlite3.IntegrityError en una excepción del dominio
    (manejo de errores según DAO_parte_2 §13.8)."""
    texto = str(error)
    if 'UNIQUE' in texto:
        campos = texto.split(':', 1)[-1].strip()
        for indice, campo in CAMPOS_DE_INDICES.items():
            if indice in campos:
                campos = campo
        return Duplicado('REGISTRO_DUPLICADO', f'Ya existe un registro con el mismo valor en: {campos}')
    if 'FOREIGN KEY' in texto:
        return DatosInvalidos('REFERENCIA_INEXISTENTE', 'Alguno de los registros relacionados no existe')
    if 'NOT NULL' in texto:
        campo = texto.split(':', 1)[-1].strip()
        return DatosInvalidos('CAMPO_OBLIGATORIO', f'Falta un dato obligatorio: {campo}')
    if 'CHECK' in texto:
        return DatosInvalidos('VALOR_NO_PERMITIDO', 'Alguno de los valores no está permitido')
    return DatosInvalidos('ERROR_INTEGRIDAD', texto)


class SQLiteDAO(DAO):
    """Implementación común sobre sqlite3. Cada DAO concreto define su SQL."""

    tabla = None
    clave = None
    columnas_actualizables = ()

    def __init__(self, db_path):
        self.db_path = db_path

    def _conn(self):
        return abrir_conexion(self.db_path)

    @contextmanager
    def _cx(self, cx=None):
        propia = cx is None
        conexion = self._conn() if propia else cx
        try:
            yield conexion
            if propia:
                conexion.commit()
        except sqlite3.IntegrityError as error:
            if propia:
                conexion.rollback()
            raise traducir_error_integridad(error) from error
        except OverflowError as error:
            # Un identificador mayor de lo que SQLite admite no puede existir (QA-14).
            if propia:
                conexion.rollback()
            raise NoEncontrado('REGISTRO_NO_ENCONTRADO', 'No existe el registro pedido') from error
        except Exception:
            if propia:
                conexion.rollback()
            raise
        finally:
            if propia:
                conexion.close()

    # ----------------------------------------------------------- utilidades
    def _consultar_uno(self, sql, parametros=(), cx=None):
        with self._cx(cx) as conexion:
            fila = conexion.execute(sql, parametros).fetchone()
            return dict(fila) if fila else None

    def _consultar_todos(self, sql, parametros=(), cx=None):
        with self._cx(cx) as conexion:
            return [dict(fila) for fila in conexion.execute(sql, parametros).fetchall()]

    def _insertar(self, sql, parametros, cx=None):
        with self._cx(cx) as conexion:
            return conexion.execute(sql, parametros).lastrowid

    def _ejecutar(self, sql, parametros=(), cx=None):
        with self._cx(cx) as conexion:
            return conexion.execute(sql, parametros).rowcount

    def _actualizar_campos(self, id_registro, campos, cx=None):
        """UPDATE de las columnas indicadas. Solo se aceptan columnas de la
        lista blanca del DAO: los nombres nunca provienen del usuario."""
        columnas = [c for c in campos if c in self.columnas_actualizables]
        if not columnas:
            return 0
        asignaciones = ', '.join(f'{columna} = ?' for columna in columnas)
        valores = [campos[columna] for columna in columnas] + [id_registro]
        return self._ejecutar(
            f'UPDATE {self.tabla} SET {asignaciones} WHERE {self.clave} = ?', valores, cx)

    def _siguiente_numero(self, prefijo, cx=None):
        """Número legible (por ejemplo P-000012). Se calcula dentro de la
        transacción del servicio, que tiene el bloqueo de escritura."""
        fila = self._consultar_uno(f'SELECT COALESCE(MAX({self.clave}), 0) + 1 AS n FROM {self.tabla}', (), cx)
        return f'{prefijo}-{fila["n"]:06d}'

    # ------------------------------------------------------- implementación
    def obtener_por_id(self, id_registro, cx=None):
        return self._consultar_uno(f'SELECT * FROM {self.tabla} WHERE {self.clave} = ?', (id_registro,), cx)
