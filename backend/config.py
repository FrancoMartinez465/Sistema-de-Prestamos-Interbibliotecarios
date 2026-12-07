"""Configuración del sistema.

Se implementa como módulo y no como Singleton: el material (semana-09,
§15.5.2) recomienda "preferir el enfoque de módulo en Python cuando sea
posible". Las tarifas y plazos los definió el grupo (decisión 37): la
consigna no los fija.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = os.environ.get('BIBLIOTECA_DB', str(BASE_DIR / 'biblioteca.db'))
SECRET_KEY = os.environ.get('BIBLIOTECA_SECRET_KEY', 'clave-de-desarrollo-cambiar-en-produccion')
FRONTEND_DIST = BASE_DIR.parent / 'frontend' / 'dist'
OPENAPI_PATH = BASE_DIR.parent / 'docs' / 'openapi.yaml'

# Plazos (en días)
DIAS_PRESTAMO = 14
DIAS_RESERVA_ASIGNADA = 3
DIAS_AVISO_VENCIMIENTO = 2
# QA-08: si el socio no retira un préstamo LISTO_PARA_RETIRO en este plazo,
# el préstamo se cancela y el ejemplar vuelve a su sede.
DIAS_RETIRO_PRESTAMO = 5

# QA-11: tamaño máximo de un pedido HTTP (bytes).
MAX_CONTENT_LENGTH = 64 * 1024

# Tarifas de multas (en pesos)
MULTA_POR_DIA_ATRASO = 500.0
MULTA_POR_DANIO = 8000.0
MULTA_POR_EXTRAVIO = 25000.0

# Sanciones
DIAS_INHABILITACION_POR_DIA_ATRASO = 2
DIAS_INHABILITACION_POR_EXTRAVIO = 30
