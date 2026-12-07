"""Excepciones del dominio.

Los servicios y los DAO lanzan estas excepciones; la capa api las traduce
a códigos HTTP (api/errores.py). Así el dominio no conoce HTTP.
"""


class ErrorDominio(Exception):
    def __init__(self, codigo, mensaje):
        super().__init__(mensaje)
        self.codigo = codigo
        self.mensaje = mensaje


class DatosInvalidos(ErrorDominio):
    """Los datos recibidos no tienen el formato o los valores esperados."""


class NoEncontrado(ErrorDominio):
    """El registro pedido no existe."""


class ReglaNegocio(ErrorDominio):
    """La operación viola una regla de negocio de la consigna."""


class Duplicado(ReglaNegocio):
    """Ya existe un registro con un valor que debe ser único."""


class TransicionInvalida(ReglaNegocio):
    """El estado actual del remito no admite la operación pedida."""


class NoAutenticado(ErrorDominio):
    """No hay una sesión iniciada."""


class SinPermiso(ErrorDominio):
    """El rol del usuario no puede realizar la operación."""
