"""Formato de los valores que aparecen en los avisos al socio (E2E-01).

Los mensajes se leen tal cual: montos y fechas con el formato argentino, y
los códigos internos (DANIO, EXTRAVIO) con su palabra en castellano.
"""
from decimal import Decimal, ROUND_HALF_UP

MOTIVOS_MULTA = {'ATRASO': 'atraso', 'DANIO': 'daño', 'EXTRAVIO': 'extravío'}


def pesos(monto):
    """8000 -> '$ 8.000,00'"""
    valor = Decimal(str(monto)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    entero, decimales = f'{valor:,.2f}'.split('.')
    return f'$ {entero.replace(",", ".")},{decimales}'


def fecha(texto):
    """'2026-10-06' o '2026-10-06 09:00:00' -> '06/10/2026'"""
    anio, mes, dia = texto[:10].split('-')
    return f'{dia}/{mes}/{anio}'


def motivo_multa(codigo):
    return MOTIVOS_MULTA.get(codigo, codigo.lower())
