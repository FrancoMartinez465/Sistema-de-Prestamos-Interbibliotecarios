"""Patrón Strategy: cálculo de multas.

Estructura según semana-09, cap. 16.3 (ejemplo de cálculo de envío):
- `EstrategiaMulta` es la interfaz con el método calcular(), como
  `EstrategiaEnvio`.
- `DatosDevolucion` cumple el papel de `Paquete`: los datos que necesita
  cada algoritmo.
- `CalculadorMulta` es el contexto, como `CalculadorEnvio`: delega el
  cálculo en la estrategia asignada y no decide cuál usar.
- La selección es externa (cap. 16.5.1): la hace DevolucionService según
  el atraso y el estado físico informado al recibir el material.

Las tarifas están en config.py (decisión 37).
"""
from abc import ABC, abstractmethod
from decimal import ROUND_HALF_UP, Decimal

import config

CENTAVO = Decimal('0.01')


def pesos(valor):
    """Monto exacto en pesos con dos decimales (QA-24: sin errores de float)."""
    return Decimal(str(valor)).quantize(CENTAVO, rounding=ROUND_HALF_UP)


def a_centavos(monto):
    return int((pesos(monto) * 100).to_integral_value())


class DatosDevolucion:
    def __init__(self, dias_atraso: int, estado_fisico: str):
        self.dias_atraso = dias_atraso
        self.estado_fisico = estado_fisico


class EstrategiaMulta(ABC):
    motivo = ''

    @abstractmethod
    def calcular(self, devolucion):
        pass


class MultaPorAtraso(EstrategiaMulta):
    motivo = 'ATRASO'

    def calcular(self, devolucion: DatosDevolucion):
        return pesos(config.MULTA_POR_DIA_ATRASO) * devolucion.dias_atraso


class MultaPorDanio(EstrategiaMulta):
    motivo = 'DANIO'

    def calcular(self, devolucion: DatosDevolucion):
        return pesos(config.MULTA_POR_DANIO)


class MultaPorExtravio(EstrategiaMulta):
    """También se aplica al material destruido: la biblioteca pierde el ejemplar."""

    motivo = 'EXTRAVIO'

    def calcular(self, devolucion: DatosDevolucion):
        return pesos(config.MULTA_POR_EXTRAVIO)


class CalculadorMulta:
    def __init__(self, estrategia: EstrategiaMulta):
        self._estrategia = estrategia

    def set_estrategia(self, estrategia: EstrategiaMulta):
        self._estrategia = estrategia

    def calcular(self, devolucion: DatosDevolucion):
        return self._estrategia.calcular(devolucion)

    @property
    def motivo(self):
        return self._estrategia.motivo
