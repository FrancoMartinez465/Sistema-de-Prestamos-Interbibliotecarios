"""Creación del esquema de la base de datos.

Uso por consola (desde la carpeta backend):
    python -m database.inicializar               crea las tablas si no existen
    python -m database.inicializar --reiniciar   borra la base y la vuelve a crear
    python -m database.inicializar --datos-prueba  además carga datos de ejemplo
"""
import argparse
import os
from pathlib import Path

import config
from database.conexion import abrir_conexion

ESQUEMA = Path(__file__).resolve().parent / 'schema.sql'
# Versión del esquema (PRAGMA user_version). La 2 incorpora las correcciones
# del reporte de QA: version_sesion, montos en centavos, nombres sin
# distinguir mayúsculas y la notificación PRESTAMO_CANCELADO.
VERSION_ESQUEMA = 2


class EsquemaDesactualizado(RuntimeError):
    pass


def crear_esquema(db_path):
    """executescript() ejecuta varias sentencias SQL de una cadena
    (DAO_parte_2, §11, métodos del cursor)."""
    conexion = abrir_conexion(db_path)
    try:
        existe = conexion.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type = 'table' AND name = 'sede'").fetchone()[0]
        version = conexion.execute('PRAGMA user_version').fetchone()[0]
        if existe and version < VERSION_ESQUEMA:
            raise EsquemaDesactualizado(
                f'La base {db_path} tiene el esquema versión {version} y el sistema necesita la '
                f'{VERSION_ESQUEMA}. Recréela con: python -m database.inicializar --reiniciar --datos-prueba')
        conexion.executescript(ESQUEMA.read_text(encoding='utf-8'))
        conexion.execute(f'PRAGMA user_version = {VERSION_ESQUEMA}')
        conexion.commit()
    finally:
        conexion.close()


def base_vacia(db_path):
    conexion = abrir_conexion(db_path)
    try:
        return conexion.execute('SELECT COUNT(*) FROM sede').fetchone()[0] == 0
    finally:
        conexion.close()


def main():
    parser = argparse.ArgumentParser(description='Inicializa la base de datos del sistema')
    parser.add_argument('--reiniciar', action='store_true', help='borra la base existente')
    parser.add_argument('--datos-prueba', action='store_true', help='carga datos de ejemplo')
    argumentos = parser.parse_args()

    if argumentos.reiniciar and os.path.exists(config.DB_PATH):
        os.remove(config.DB_PATH)
    crear_esquema(config.DB_PATH)
    print(f'Esquema listo en {config.DB_PATH}')

    if argumentos.datos_prueba:
        from database.datos_prueba import cargar
        if base_vacia(config.DB_PATH):
            cargar(config.DB_PATH)
            print('Datos de ejemplo cargados')
        else:
            print('La base ya tiene datos: no se cargaron datos de ejemplo (use --reiniciar)')


if __name__ == '__main__':
    main()
