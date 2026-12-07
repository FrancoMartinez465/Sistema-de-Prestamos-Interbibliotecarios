"""Procesos completos de la consigna, de punta a punta."""
import pytest

import config
import reloj
from excepciones import ReglaNegocio


def estado_ejemplar(escenario, ejemplar):
    return escenario.s.ejemplares.obtener(ejemplar['id_ejemplar'])


def tipos_notificados(escenario, socio=None):
    filtros = {'id_socio': socio['id_socio']} if socio else {}
    return [n['tipo'] for n in escenario.s.notificaciones.listar(filtros)]


# ------------------------------------------------------ préstamo interbibliotecario
def test_ciclo_interbibliotecario_completo_con_retorno(escenario):
    s = escenario.s
    prestamo = escenario.prestamo_interbibliotecario()
    assert (prestamo['tipo'], prestamo['estado']) == ('INTERBIBLIOTECARIO', 'SOLICITADO')
    assert prestamo['sede_destino'] == 'Norte'  # decisión 33: sede del empleado

    remito = escenario.remito_envio(prestamo)
    assert s.prestamos.obtener(prestamo['id_prestamo'])['estado'] == 'EN_PREPARACION'
    remito = escenario.llevar_a_destino(remito)
    assert remito['estado_actual'] == 'RECIBIDO_CONFORME'
    assert s.prestamos.obtener(prestamo['id_prestamo'])['estado'] == 'LISTO_PARA_RETIRO'
    ejemplar = estado_ejemplar(escenario, escenario.ejemplar)
    assert (ejemplar['estado_circulacion'], ejemplar['sede_actual']) == ('EN_SEDE_DESTINO', 'Norte')
    assert tipos_notificados(escenario, escenario.socio) == ['LISTO_PARA_RETIRO']

    s.prestamos.entregar(prestamo['id_prestamo'], escenario.bib_norte)
    devolucion = s.devoluciones.registrar(prestamo['id_prestamo'], {'estado_fisico_devuelto': 'BUENO'},
                                          escenario.bib_norte)
    assert devolucion['dias_atraso'] == 0 and devolucion['multas'] == []
    assert estado_ejemplar(escenario, escenario.ejemplar)['estado_circulacion'] == 'PENDIENTE_RETORNO'

    retorno = s.remitos.crear({'tipo': 'RETORNO', 'id_sede_destino': escenario.centro['id_sede'],
                               'ejemplares': [escenario.ejemplar['id_ejemplar']]}, escenario.log_norte)
    for operacion in ('empaquetar', 'despachar'):
        getattr(s.remitos, operacion)(retorno['id_remito'], {}, escenario.log_norte)
    s.remitos.arribar(retorno['id_remito'], {}, escenario.log_centro)
    retorno = s.remitos.recibir(retorno['id_remito'], {}, escenario.log_centro)
    assert retorno['estado_actual'] == 'RECIBIDO_CONFORME'
    ejemplar = estado_ejemplar(escenario, escenario.ejemplar)
    assert (ejemplar['estado_circulacion'], ejemplar['sede_actual']) == ('DISPONIBLE', 'Centro')
    assert s.socios.historial_lecturas(escenario.socio['id_socio'])[0]['titulo'] == 'Rayuela'


def test_no_se_envia_un_prestamo_local_ni_uno_de_otra_ruta(escenario):
    s = escenario.s
    local = s.prestamos.registrar({'id_socio': escenario.socio['id_socio'],
                                   'id_ejemplar': escenario.ejemplar['id_ejemplar']}, escenario.bib_centro)
    assert local['tipo'] == 'LOCAL'
    with pytest.raises(ReglaNegocio) as error:
        escenario.remito_envio(local)
    assert error.value.codigo == 'PRESTAMO_NO_INTERBIBLIOTECARIO'
    sur = escenario.sede('Sur')
    otro = s.prestamos.registrar({'id_socio': escenario.socio2['id_socio'],
                                  'id_ejemplar': escenario.ejemplar2['id_ejemplar'],
                                  'id_sede_destino': sur['id_sede']}, escenario.bib_norte)
    with pytest.raises(ReglaNegocio) as error:
        escenario.remito_envio(otro)
    assert error.value.codigo == 'PRESTAMO_FUERA_DE_RUTA'


def test_un_ejemplar_no_viaja_en_dos_remitos(escenario):
    prestamo = escenario.prestamo_interbibliotecario()
    escenario.remito_envio(prestamo)
    with pytest.raises(ReglaNegocio):
        escenario.remito_envio(prestamo)  # ya no está SOLICITADO


# -------------------------------------------------------- revisión de recepción
def test_recepcion_con_incidencias_ejemplar_por_ejemplar(escenario):
    s = escenario.s
    p1 = escenario.prestamo_interbibliotecario()
    p2 = escenario.prestamo_interbibliotecario(ejemplar=escenario.ejemplar2, socio=escenario.socio2)
    remito = escenario.remito_envio(p1, p2)
    detalle_p2 = next(d for d in remito['detalles'] if d['id_prestamo'] == p2['id_prestamo'])
    remito = escenario.llevar_a_destino(remito, recepciones=[
        {'id_detalle': detalle_p2['id_detalle'], 'estado_recepcion': 'DANIADO', 'observaciones': 'Tapa rota'}])
    assert remito['estado_actual'] == 'RECIBIDO_CON_INCIDENCIAS'
    assert s.prestamos.obtener(p1['id_prestamo'])['estado'] == 'LISTO_PARA_RETIRO'
    assert s.prestamos.obtener(p2['id_prestamo'])['estado'] == 'CANCELADO'
    danado = estado_ejemplar(escenario, escenario.ejemplar2)
    assert (danado['estado_circulacion'], danado['estado_fisico'], danado['sede_actual']) == (
        'EN_REPARACION', 'DANIADO', 'Norte')
    # Reparado fuera de su sede: queda pendiente de retorno, no disponible.
    reparado = s.ejemplares.cambiar_estado(escenario.ejemplar2['id_ejemplar'],
                                           {'estado': 'DISPONIBLE', 'estado_fisico': 'REGULAR'},
                                           escenario.bib_norte, s.notificaciones.notificar)
    assert reparado['estado_circulacion'] == 'PENDIENTE_RETORNO'


def test_remito_extraviado(escenario):
    s = escenario.s
    prestamo = escenario.prestamo_interbibliotecario()
    remito = escenario.remito_envio(prestamo)
    s.remitos.empaquetar(remito['id_remito'], {}, escenario.log_centro)
    s.remitos.despachar(remito['id_remito'], {}, escenario.log_centro)
    remito = s.remitos.extraviar(remito['id_remito'], {'observacion': 'El transporte no llegó'},
                                 escenario.log_centro)
    assert remito['estado_actual'] == 'EXTRAVIADO'
    assert remito['historial'][-1]['observacion'] == 'El transporte no llegó'
    assert s.prestamos.obtener(prestamo['id_prestamo'])['estado'] == 'CANCELADO'
    assert estado_ejemplar(escenario, escenario.ejemplar)['estado_circulacion'] == 'EXTRAVIADO'


def test_remito_anulado_libera_los_prestamos_para_otro_envio(escenario):
    s = escenario.s
    prestamo = escenario.prestamo_interbibliotecario()
    remito = escenario.remito_envio(prestamo)
    assert s.remitos.anular(remito['id_remito'], {}, escenario.log_centro)['estado_actual'] == 'ANULADO'
    assert s.prestamos.obtener(prestamo['id_prestamo'])['estado'] == 'SOLICITADO'
    assert escenario.remito_envio(prestamo)['estado_actual'] == 'GENERADO'


# ---------------------------------------------------------------------- reservas
def test_cola_de_reservas_con_asignacion_y_aviso(escenario):
    s = escenario.s
    # Se ocupan los dos ejemplares del libro.
    escenario.prestamo_interbibliotecario()
    local = s.prestamos.registrar({'id_socio': escenario.socio2['id_socio'],
                                   'id_ejemplar': escenario.ejemplar2['id_ejemplar'], 'entregar_ahora': True},
                                  escenario.bib_centro)
    tercero = escenario.nuevo_socio('40000000', 'carla@mail.com')
    reserva = s.reservas.crear({'id_socio': tercero['id_socio'], 'id_libro': escenario.libro['id_libro']},
                               escenario.bib_norte)
    assert reserva['estado'] == 'PENDIENTE'
    s.devoluciones.registrar(local['id_prestamo'], {'estado_fisico_devuelto': 'BUENO'}, escenario.bib_centro)
    reserva = s.reservas.obtener(reserva['id_reserva'])
    assert (reserva['estado'], reserva['id_ejemplar_asignado']) == ('ASIGNADA', escenario.ejemplar2['id_ejemplar'])
    assert tipos_notificados(escenario, tercero) == ['RESERVA_DISPONIBLE']
    # Con la reserva asignada, el préstamo hacia Norte es interbibliotecario.
    prestamo = s.prestamos.registrar({'id_socio': tercero['id_socio'], 'id_reserva': reserva['id_reserva']},
                                     escenario.bib_norte)
    assert prestamo['tipo'] == 'INTERBIBLIOTECARIO'


def test_reserva_asignada_que_no_se_retira_expira_y_pasa_al_siguiente(escenario):
    s = escenario.s
    s.prestamos.registrar({'id_socio': escenario.socio2['id_socio'],
                           'id_ejemplar': escenario.ejemplar2['id_ejemplar'], 'entregar_ahora': True},
                          escenario.bib_centro)
    primera = s.reservas.crear({'id_socio': escenario.socio['id_socio'], 'id_libro': escenario.libro['id_libro']},
                               escenario.bib_norte)
    assert primera['estado'] == 'ASIGNADA'
    tercero = escenario.nuevo_socio('40000000', 'carla@mail.com')
    segunda = s.reservas.crear({'id_socio': tercero['id_socio'], 'id_libro': escenario.libro['id_libro']},
                               escenario.bib_norte)
    assert segunda['estado'] == 'PENDIENTE'
    reloj.avanzar(days=config.DIAS_RESERVA_ASIGNADA, hours=1)
    assert s.vencimientos.procesar()['reservas_expiradas'] == 1
    assert s.reservas.obtener(primera['id_reserva'])['estado'] == 'EXPIRADA'
    assert s.reservas.obtener(segunda['id_reserva'])['estado'] == 'ASIGNADA'


def test_cancelar_una_reserva_asignada_libera_el_ejemplar(escenario):
    s = escenario.s
    reserva = s.reservas.crear({'id_socio': escenario.socio['id_socio'], 'id_libro': escenario.libro['id_libro']},
                               escenario.bib_norte)
    s.reservas.cancelar(reserva['id_reserva'], escenario.bib_norte)
    ejemplar = s.ejemplares.obtener(reserva['id_ejemplar_asignado'])
    assert ejemplar['estado_circulacion'] == 'DISPONIBLE'


# ------------------------------------------------------- devoluciones y multas
def test_devolucion_tardia_y_con_danio_genera_dos_multas_e_inhabilita(escenario):
    s = escenario.s
    prestamo = s.prestamos.registrar({'id_socio': escenario.socio['id_socio'],
                                      'id_ejemplar': escenario.ejemplar['id_ejemplar'], 'entregar_ahora': True},
                                     escenario.bib_centro)
    reloj.avanzar(days=config.DIAS_PRESTAMO + 3)
    devolucion = s.devoluciones.registrar(prestamo['id_prestamo'], {'estado_fisico_devuelto': 'DANIADO'},
                                          escenario.bib_centro)
    assert devolucion['dias_atraso'] == 3
    assert sorted((m['motivo'], m['monto']) for m in devolucion['multas']) == [
        ('ATRASO', 3 * config.MULTA_POR_DIA_ATRASO), ('DANIO', config.MULTA_POR_DANIO)]
    socio = s.socios.obtener(escenario.socio['id_socio'])
    assert not socio['puede_operar'] and socio['inhabilitacion_vigente']['motivo'] == 'ATRASO'
    assert estado_ejemplar(escenario, escenario.ejemplar)['estado_circulacion'] == 'EN_REPARACION'
    assert tipos_notificados(escenario, escenario.socio).count('MULTA') == 2
    multa = s.multas.listar({'id_socio': escenario.socio['id_socio']})[0]
    assert s.multas.pagar(multa['id_multa'])['estado'] == 'PAGADA'
    with pytest.raises(ReglaNegocio):
        s.multas.pagar(multa['id_multa'])


def test_material_destruido_da_de_baja_el_ejemplar(escenario):
    s = escenario.s
    prestamo = s.prestamos.registrar({'id_socio': escenario.socio['id_socio'],
                                      'id_ejemplar': escenario.ejemplar['id_ejemplar'], 'entregar_ahora': True},
                                     escenario.bib_centro)
    devolucion = s.devoluciones.registrar(prestamo['id_prestamo'], {'estado_fisico_devuelto': 'DESTRUIDO'},
                                          escenario.bib_centro)
    assert [m['motivo'] for m in devolucion['multas']] == ['EXTRAVIO']
    ejemplar = estado_ejemplar(escenario, escenario.ejemplar)
    assert (ejemplar['estado_circulacion'], ejemplar['estado_fisico']) == ('BAJA', 'DESTRUIDO')


def test_no_se_devuelve_un_prestamo_que_no_esta_activo(escenario):
    prestamo = escenario.prestamo_interbibliotecario()
    with pytest.raises(ReglaNegocio) as error:
        escenario.s.devoluciones.registrar(prestamo['id_prestamo'], {'estado_fisico_devuelto': 'BUENO'},
                                           escenario.bib_norte)
    assert error.value.codigo == 'PRESTAMO_NO_DEVOLVIBLE'


def test_cancelar_un_prestamo_solicitado_libera_el_ejemplar(escenario):
    s = escenario.s
    prestamo = escenario.prestamo_interbibliotecario()
    assert s.prestamos.cancelar(prestamo['id_prestamo'], escenario.bib_norte)['estado'] == 'CANCELADO'
    assert estado_ejemplar(escenario, escenario.ejemplar)['estado_circulacion'] == 'DISPONIBLE'


# ----------------------------------------------------------------------- reportes
def test_reportes_con_datos(escenario):
    s = escenario.s
    escenario.prestamo_entregado()  # remito Centro -> Norte de 24 h
    p2 = escenario.prestamo_interbibliotecario(ejemplar=escenario.ejemplar2, socio=escenario.socio2)
    remito2 = escenario.remito_envio(p2)
    detalle = remito2['detalles'][0]
    escenario.llevar_a_destino(remito2, horas_viaje=12, recepciones=[
        {'id_detalle': detalle['id_detalle'], 'estado_recepcion': 'EXTRAVIADO'}])

    activos = s.reportes.prestamos_activos({})
    assert activos['total_prestamos_abiertos'] == 1
    assert activos['resumen_por_estado'] == [{'estado': 'ACTIVO', 'cantidad': 1}]

    reloj.avanzar(days=config.DIAS_PRESTAMO + 2)
    vencidos = s.reportes.vencidos_y_multas({})
    assert vencidos['total_vencidos'] == 1
    assert vencidos['vencidos'][0]['multa_estimada'] == vencidos['vencidos'][0]['dias_atraso'] * \
        config.MULTA_POR_DIA_ATRASO

    envios = s.reportes.envios_e_incidencias({})
    assert (envios['remitos_finalizados'], envios['remitos_exitosos'], envios['tasa_exito']) == (2, 1, 50.0)
    assert {'tipo': 'EXTRAVIADO', 'cantidad': 1} in envios['incidencias_por_tipo']

    movimiento = s.reportes.movimiento_entre_sedes({})
    ruta = movimiento['rutas'][0]
    assert (ruta['sede_origen'], ruta['sede_destino'], ruta['remitos'], ruta['ejemplares']) == ('Centro', 'Norte', 2, 2)
    assert ruta['horas_promedio_transito'] == 18.0
    assert movimiento['horas_promedio_transito_general'] == 18.0
