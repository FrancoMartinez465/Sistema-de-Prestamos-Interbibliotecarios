"""Consulta y pago de multas."""
import reloj
from excepciones import ReglaNegocio
from services import reglas
from services import validaciones as v

ESTADOS = ('PENDIENTE', 'PAGADA', 'ANULADA')


class MultaService:
    def __init__(self, multa_dao):
        self.multa_dao = multa_dao

    def listar(self, filtros):
        return self.multa_dao.listar(
            id_socio=v.entero(filtros, 'id_socio', obligatorio=False),
            estado=v.opcion(filtros, 'estado', ESTADOS, obligatorio=False))

    def pagar(self, id_multa):
        """QA-01: verificar y escribir en dos pasos permitía pagar la misma multa
        varias veces con pedidos simultáneos. El UPDATE condicional es atómico."""
        reglas.obtener_o_error(self.multa_dao, id_multa, 'multa')
        if self.multa_dao.pagar_si_pendiente(id_multa, reloj.texto_fecha()) == 0:
            multa = self.multa_dao.obtener_por_id(id_multa)
            raise ReglaNegocio('MULTA_NO_PENDIENTE', f'La multa ya está {multa["estado"].lower()}')
        return self.multa_dao.obtener_por_id(id_multa)
