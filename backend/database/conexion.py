"""Conexión a SQLite.

Sigue el recorrido de la guía de la cátedra (Programa -> Conexión ->
Cursor -> SQL -> SQLite) y el manejo de transacciones de DAO_parte_2 §13.7:
commit() confirma la unidad de trabajo y rollback() la deshace.
"""
import sqlite3
import unicodedata
from contextlib import contextmanager


def normalizar_texto(texto):
    """Clave de comparación de nombres: sin acentos, sin distinguir mayúsculas
    (también las acentuadas, que COLLATE NOCASE no cubre) y con los espacios
    unificados. "CORTÁZAR" y "cortazar" son el mismo autor (QA-10)."""
    if texto is None:
        return None
    sin_acentos = ''.join(c for c in unicodedata.normalize('NFKD', texto) if not unicodedata.combining(c))
    return ' '.join(sin_acentos.casefold().split())


def abrir_conexion(db_path):
    """Abre una conexión configurada para el sistema.

    - row_factory = sqlite3.Row: filas accesibles por nombre de columna
      (DAO_parte_2 §13.5.2).
    - PRAGMA foreign_keys = ON: SQLite no controla las claves foráneas por
      defecto (propuesta técnica, no figura en el material).
    """
    conexion = sqlite3.connect(db_path, timeout=10)
    conexion.row_factory = sqlite3.Row
    conexion.execute('PRAGMA foreign_keys = ON')
    # Función usada por los índices únicos de nombres (schema.sql). Debe estar
    # registrada en toda conexión que escriba en esas tablas.
    conexion.create_function('normalizar', 1, normalizar_texto, deterministic=True)
    return conexion


@contextmanager
def transaccion(db_path):
    """Unidad de trabajo que abarca varios DAO (decisión 15, opción B).

    El servicio abre la transacción, pasa la conexión a cada DAO y, al
    terminar el bloque, se confirma todo junto o se deshace todo junto.
    BEGIN IMMEDIATE toma el bloqueo de escritura al inicio para que dos
    pedidos simultáneos no lean el mismo ejemplar como disponible.
    """
    conexion = abrir_conexion(db_path)
    try:
        conexion.execute('BEGIN IMMEDIATE')
        yield conexion
        conexion.commit()
    except Exception:
        conexion.rollback()
        raise
    finally:
        # El "with" de sqlite3 no cierra la conexión: se cierra explícitamente.
        conexion.close()
