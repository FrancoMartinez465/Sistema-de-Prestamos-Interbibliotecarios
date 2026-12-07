"""Fecha y hora del sistema.

Centralizar el reloj permite que las pruebas y los datos de ejemplo
fijen una fecha (por ejemplo, para generar préstamos vencidos).
"""
from datetime import date, datetime, timedelta

_momento_fijo = None


def ahora():
    if _momento_fijo is not None:
        return _momento_fijo
    return datetime.now().replace(microsecond=0)


def hoy():
    return ahora().date()


def fijar(momento):
    """Fija el reloj en un momento dado (datetime)."""
    global _momento_fijo
    _momento_fijo = momento.replace(microsecond=0)


def avanzar(**intervalo):
    """Adelanta el reloj fijo (por ejemplo avanzar(days=3, hours=2))."""
    fijar(ahora() + timedelta(**intervalo))


def liberar():
    global _momento_fijo
    _momento_fijo = None


def texto_fecha_hora(momento=None):
    return (momento or ahora()).strftime('%Y-%m-%d %H:%M:%S')


def texto_fecha(dia=None):
    return (dia or hoy()).isoformat()


def a_fecha(texto):
    return date.fromisoformat(texto[:10])
