"""Validación de los datos de entrada.

Estas funciones controlan el formato; las reglas de negocio de la consigna
están en services/reglas.py.
"""
import re
from datetime import date

from excepciones import DatosInvalidos

_PATRON_HORA = re.compile(r'^([01]\d|2[0-3]):[0-5]\d$')
_PATRON_EMAIL = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')
_PATRON_DIGITOS = re.compile(r'^\s*\d+\s*$')

# Largo máximo por defecto de un texto (QA-11). Los campos largos lo amplían.
LARGO_MAXIMO = 200
LARGO_OBSERVACIONES = 500
# Mayor entero que admite SQLite (QA-14).
ENTERO_MAXIMO = 2 ** 63 - 1
FECHA_MINIMA = date(1900, 1, 1)


def requeridos(datos, *campos):
    faltantes = [c for c in campos if datos.get(c) is None or str(datos.get(c)).strip() == '']
    if faltantes:
        raise DatosInvalidos('CAMPOS_OBLIGATORIOS', f'Faltan datos obligatorios: {", ".join(faltantes)}')


def texto(datos, campo, obligatorio=True, maximo=LARGO_MAXIMO):
    valor = datos.get(campo)
    if valor is None or str(valor).strip() == '':
        if obligatorio:
            raise DatosInvalidos('CAMPOS_OBLIGATORIOS', f'Falta el dato obligatorio: {campo}')
        return None
    valor = str(valor).strip()
    if len(valor) > maximo:
        raise DatosInvalidos('TEXTO_DEMASIADO_LARGO', f'{campo} admite como máximo {maximo} caracteres')
    return valor


def entero(datos, campo, obligatorio=True, minimo=None, maximo=None):
    """Acepta un entero JSON o un texto de dígitos (los filtros de la URL
    llegan como texto). Rechaza decimales en lugar de truncarlos (QA-13) y
    valores que SQLite no puede guardar (QA-14)."""
    valor = datos.get(campo)
    if valor is None or valor == '':
        if obligatorio:
            raise DatosInvalidos('CAMPOS_OBLIGATORIOS', f'Falta el dato obligatorio: {campo}')
        return None
    if isinstance(valor, bool) or not (isinstance(valor, int)
                                       or (isinstance(valor, str) and _PATRON_DIGITOS.match(valor))):
        raise DatosInvalidos('TIPO_INVALIDO', f'{campo} debe ser un número entero')
    numero = int(valor)
    if numero > ENTERO_MAXIMO:
        raise DatosInvalidos('VALOR_FUERA_DE_RANGO', f'{campo} es demasiado grande')
    if minimo is not None and numero < minimo:
        raise DatosInvalidos('VALOR_FUERA_DE_RANGO', f'{campo} debe ser mayor o igual a {minimo}')
    if maximo is not None and numero > maximo:
        raise DatosInvalidos('VALOR_FUERA_DE_RANGO', f'{campo} debe ser menor o igual a {maximo}')
    return numero


def booleano(datos, campo, defecto=False):
    """Solo acepta true o false de JSON: el texto "false" es verdadero en
    Python y producía el efecto contrario al pedido (QA-09)."""
    valor = datos.get(campo)
    if valor is None:
        return defecto
    if not isinstance(valor, bool):
        raise DatosInvalidos('TIPO_INVALIDO', f'{campo} debe ser true o false')
    return valor


def lista_enteros(datos, campo, obligatorio=True):
    valor = datos.get(campo)
    if not valor:
        if obligatorio:
            raise DatosInvalidos('CAMPOS_OBLIGATORIOS', f'{campo} debe tener al menos un elemento')
        return []
    if not isinstance(valor, list):
        raise DatosInvalidos('TIPO_INVALIDO', f'{campo} debe ser una lista')
    resultado = [entero({'v': v}, 'v') for v in valor]
    if len(set(resultado)) != len(resultado):
        raise DatosInvalidos('VALORES_REPETIDOS', f'{campo} tiene elementos repetidos')
    return resultado


def opcion(datos, campo, permitidos, obligatorio=True, defecto=None):
    valor = datos.get(campo, defecto)
    if valor is None or valor == '':
        if obligatorio:
            raise DatosInvalidos('CAMPOS_OBLIGATORIOS', f'Falta el dato obligatorio: {campo}')
        return defecto
    valor = str(valor).strip().upper()
    if valor not in permitidos:
        raise DatosInvalidos('VALOR_NO_PERMITIDO',
                             f'{campo} debe ser uno de: {", ".join(permitidos)}')
    return valor


def fecha(datos, campo, obligatorio=True, minima=None, maxima=None):
    valor = texto(datos, campo, obligatorio)
    if valor is None:
        return None
    try:
        dia = date.fromisoformat(valor)
    except ValueError:
        raise DatosInvalidos('FECHA_INVALIDA', f'{campo} debe tener el formato AAAA-MM-DD') from None
    if minima and dia < minima:
        raise DatosInvalidos('FECHA_FUERA_DE_RANGO', f'{campo} no puede ser anterior al {minima.isoformat()}')
    if maxima and dia > maxima:
        raise DatosInvalidos('FECHA_FUERA_DE_RANGO', f'{campo} no puede ser posterior al {maxima.isoformat()}')
    return dia.isoformat()


def hora(datos, campo):
    valor = texto(datos, campo)
    if not _PATRON_HORA.match(valor):
        raise DatosInvalidos('HORA_INVALIDA', f'{campo} debe tener el formato HH:MM')
    return valor


def email(datos, campo, obligatorio=True):
    valor = texto(datos, campo, obligatorio, maximo=100)
    if valor is not None and not _PATRON_EMAIL.match(valor):
        raise DatosInvalidos('EMAIL_INVALIDO', f'{campo} no es un email válido')
    return valor.lower() if valor else None
