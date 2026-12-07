"""Proceso 8: registrar devoluciones y el estado físico del material devuelto.

Aplica el patrón Strategy (semana-09 §16.3): este servicio es el cliente
que elige la estrategia de multa según el atraso y el estado físico, y la
asigna al CalculadorMulta con set_estrategia() (selección externa, §16.5.1).
"""
from datetime import timedelta

import config
import reloj
from database.conexion import transaccion
from excepciones import ReglaNegocio
from patrones.estrategias_multa import (CalculadorMulta, DatosDevolucion, MultaPorAtraso, MultaPorDanio,
                                        MultaPorExtravio, a_centavos)
from services import reglas, textos
from services import validaciones as v

ESTADOS_FISICOS = ('BUENO', 'REGULAR', 'DANIADO', 'DESTRUIDO')


def elegir_estrategias(devolucion):
    """Estrategias de multa que corresponden a la devolución (puede haber más de una)."""
    estrategias = []
    if devolucion.dias_atraso > 0:
        estrategias.append(MultaPorAtraso())
    if devolucion.estado_fisico == 'DANIADO':
        estrategias.append(MultaPorDanio())
    if devolucion.estado_fisico == 'DESTRUIDO':
        estrategias.append(MultaPorExtravio())
    return estrategias


class DevolucionService:
    def __init__(self, db_path, prestamo_dao, devolucion_dao, multa_dao, ejemplar_dao, sede_dao,
                 socio_service, ejemplar_service, notificaciones):
        self.db_path = db_path
        self.prestamo_dao = prestamo_dao
        self.devolucion_dao = devolucion_dao
        self.multa_dao = multa_dao
        self.ejemplar_dao = ejemplar_dao
        self.sede_dao = sede_dao
        self.socios = socio_service
        self.ejemplares = ejemplar_service
        self.notificaciones = notificaciones

    def listar(self, filtros):
        return self.devolucion_dao.listar(id_sede=v.entero(filtros, 'id_sede', obligatorio=False))

    def registrar(self, id_prestamo, datos, sesion):
        estado_fisico = v.opcion(datos, 'estado_fisico_devuelto', ESTADOS_FISICOS)
        # QA-06: el material se recibe en la sede del empleado que registra la
        # devolución; el pedido no puede declarar otra (movería el ejemplar).
        id_sede_recepcion = sesion['id_sede']
        sede_pedida = v.entero(datos, 'id_sede_recepcion', obligatorio=False)
        if sede_pedida is not None and sede_pedida != id_sede_recepcion:
            raise ReglaNegocio('SEDE_INCORRECTA', 'La devolución se registra en la sede del empleado')
        observaciones = v.texto(datos, 'observaciones', obligatorio=False, maximo=v.LARGO_OBSERVACIONES)
        pendientes = []
        with transaccion(self.db_path) as cx:
            prestamo = reglas.obtener_o_error(self.prestamo_dao, id_prestamo, 'prestamo', cx)
            if prestamo['estado'] not in ('ACTIVO', 'VENCIDO'):
                raise ReglaNegocio('PRESTAMO_NO_DEVOLVIBLE',
                                   f'El préstamo {prestamo["nro_prestamo"]} está {prestamo["estado"]}: '
                                   'solo se devuelven préstamos activos o vencidos')
            reglas.exigir_sede_activa(self.sede_dao, id_sede_recepcion, cx)
            hoy = reloj.hoy()
            dias_atraso = max(0, (hoy - reloj.a_fecha(prestamo['fecha_vencimiento'])).days)

            self.devolucion_dao.crear({
                'id_prestamo': id_prestamo, 'id_sede_recepcion': id_sede_recepcion,
                'id_empleado': sesion['id_empleado'], 'fecha_hora': reloj.texto_fecha_hora(),
                'estado_fisico_devuelto': estado_fisico, 'dias_atraso': dias_atraso,
                'observaciones': observaciones,
            }, cx)
            self.prestamo_dao.actualizar(id_prestamo, {'estado': 'DEVUELTO'}, cx)
            self._actualizar_ejemplar(cx, prestamo, estado_fisico, id_sede_recepcion, pendientes, sesion)

            multas = self._generar_multas(cx, prestamo, DatosDevolucion(dias_atraso, estado_fisico))
            self._sancionar(cx, prestamo, dias_atraso, estado_fisico, hoy)
            if multas:
                sujeto = self.notificaciones.prestamo_observable(prestamo)
                for multa in multas:
                    self.notificaciones.agregar(
                        pendientes, sujeto, 'MULTA',
                        f'Se generó una multa de {textos.pesos(multa["monto"])} por {textos.motivo_multa(multa["motivo"])} '
                        f'en el préstamo {prestamo["nro_prestamo"]} ("{prestamo["titulo"]}").')
        self.notificaciones.notificar(pendientes)
        resultado = self.devolucion_dao.obtener_por_prestamo(id_prestamo)
        resultado['multas'] = self.multa_dao.listar(id_prestamo=id_prestamo)
        return resultado

    def _actualizar_ejemplar(self, cx, prestamo, estado_fisico, id_sede_recepcion, pendientes, sesion):
        ejemplar = self.ejemplar_dao.obtener_por_id(prestamo['id_ejemplar'], cx)
        motivo = f'Devolución del préstamo {prestamo["nro_prestamo"]} ({estado_fisico})'
        argumentos = dict(id_empleado=sesion['id_empleado'], motivo=motivo, estado_fisico=estado_fisico,
                          id_sede_actual=id_sede_recepcion)
        if estado_fisico == 'DESTRUIDO':
            self.ejemplares.registrar_cambio(cx, ejemplar, 'BAJA', **argumentos)
        elif id_sede_recepcion != ejemplar['id_sede_propietaria']:
            # Se devolvió en otra sede: debe volver a la suya con un remito de retorno.
            self.ejemplares.registrar_cambio(cx, ejemplar, 'PENDIENTE_RETORNO', **argumentos)
        elif estado_fisico == 'DANIADO':
            self.ejemplares.registrar_cambio(cx, ejemplar, 'EN_REPARACION', **argumentos)
        else:
            self.ejemplares.liberar(cx, ejemplar, pendientes, sesion['id_empleado'], motivo,
                                    estado_fisico=estado_fisico, id_sede_actual=id_sede_recepcion)

    def _generar_multas(self, cx, prestamo, devolucion):
        multas = []
        estrategias = elegir_estrategias(devolucion)
        if not estrategias:
            return multas
        calculador = CalculadorMulta(estrategias[0])
        for estrategia in estrategias:
            calculador.set_estrategia(estrategia)
            monto = calculador.calcular(devolucion)
            multa = {'id_prestamo': prestamo['id_prestamo'], 'motivo': calculador.motivo, 'monto': monto,
                     'monto_centavos': a_centavos(monto), 'fecha_generacion': reloj.texto_fecha()}
            self.multa_dao.crear(multa, cx)
            multas.append(multa)
        return multas

    def _sancionar(self, cx, prestamo, dias_atraso, estado_fisico, hoy):
        if dias_atraso > 0:
            dias = dias_atraso * config.DIAS_INHABILITACION_POR_DIA_ATRASO
            self.socios.registrar_inhabilitacion(
                cx, prestamo['id_socio'], 'ATRASO', hoy.isoformat(), (hoy + timedelta(days=dias)).isoformat(),
                prestamo['id_prestamo'], f'{dias_atraso} día(s) de atraso en {prestamo["nro_prestamo"]}')
        if estado_fisico == 'DESTRUIDO':
            dias = config.DIAS_INHABILITACION_POR_EXTRAVIO
            self.socios.registrar_inhabilitacion(
                cx, prestamo['id_socio'], 'EXTRAVIO', hoy.isoformat(), (hoy + timedelta(days=dias)).isoformat(),
                prestamo['id_prestamo'], f'Material destruido en {prestamo["nro_prestamo"]}')
