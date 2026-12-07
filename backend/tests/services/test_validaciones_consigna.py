"""Las validaciones de negocio de la consigna, una por una."""
import pytest

import reloj
from excepciones import Duplicado, ReglaNegocio


def codigo_de(error):
    return error.value.codigo


# 1. No prestar ejemplares no disponibles ---------------------------------------
def test_no_se_presta_un_ejemplar_ya_prestado(escenario):
    escenario.prestamo_interbibliotecario()
    with pytest.raises(ReglaNegocio) as error:
        escenario.prestamo_interbibliotecario(socio=escenario.socio2)
    assert codigo_de(error) == 'EJEMPLAR_NO_DISPONIBLE'


def test_no_se_presta_un_ejemplar_en_reparacion(escenario):
    s = escenario.s
    s.ejemplares.cambiar_estado(escenario.ejemplar['id_ejemplar'], {'estado': 'EN_REPARACION'},
                                escenario.bib_centro, s.notificaciones.notificar)
    with pytest.raises(ReglaNegocio) as error:
        escenario.prestamo_interbibliotecario()
    assert codigo_de(error) == 'EJEMPLAR_NO_DISPONIBLE'


def test_un_ejemplar_reservado_solo_se_presta_a_su_reserva(escenario):
    s = escenario.s
    reserva = s.reservas.crear({'id_socio': escenario.socio['id_socio'], 'id_libro': escenario.libro['id_libro']},
                               escenario.bib_norte)
    reservado = reserva['id_ejemplar_asignado']
    with pytest.raises(ReglaNegocio) as error:
        s.prestamos.registrar({'id_socio': escenario.socio2['id_socio'], 'id_ejemplar': reservado},
                              escenario.bib_norte)
    assert codigo_de(error) == 'EJEMPLAR_NO_DISPONIBLE'
    prestamo = s.prestamos.registrar({'id_socio': escenario.socio['id_socio'],
                                      'id_reserva': reserva['id_reserva']}, escenario.bib_norte)
    assert prestamo['id_ejemplar'] == reservado
    assert s.reservas.obtener(reserva['id_reserva'])['estado'] == 'CUMPLIDA'


# 2. No prestar material a socios inhabilitados -----------------------------------
def test_no_se_presta_a_un_socio_inhabilitado(escenario):
    escenario.s.socios.inhabilitar(escenario.socio['id_socio'], {'motivo': 'ADMINISTRATIVO'})
    with pytest.raises(ReglaNegocio) as error:
        escenario.prestamo_interbibliotecario()
    assert codigo_de(error) == 'SOCIO_INHABILITADO'


def test_tampoco_puede_reservar_un_socio_inhabilitado(escenario):
    escenario.s.socios.inhabilitar(escenario.socio['id_socio'], {})
    with pytest.raises(ReglaNegocio) as error:
        escenario.s.reservas.crear({'id_socio': escenario.socio['id_socio'],
                                    'id_libro': escenario.libro['id_libro']}, escenario.bib_norte)
    assert codigo_de(error) == 'SOCIO_INHABILITADO'


def test_rehabilitado_el_mismo_dia_puede_volver_a_operar(escenario):
    socios = escenario.s.socios
    socios.inhabilitar(escenario.socio['id_socio'], {})
    socio = socios.rehabilitar(escenario.socio['id_socio'])
    assert socio['puede_operar'] and socio['estado'] == 'HABILITADO'
    assert socio['inhabilitaciones'][0]['fecha_levantamiento'] == reloj.texto_fecha()
    assert escenario.prestamo_interbibliotecario()['estado'] == 'SOLICITADO'


def test_la_sancion_con_fecha_de_fin_vence_sola(escenario):
    socios = escenario.s.socios
    socios.inhabilitar(escenario.socio['id_socio'], {'fecha_hasta': '2026-09-03'})
    reloj.avanzar(days=3)
    assert socios.obtener(escenario.socio['id_socio'])['puede_operar']
    assert escenario.prestamo_interbibliotecario()['estado'] == 'SOLICITADO'
    escenario.s.vencimientos.procesar()  # sincroniza el estado mostrado
    assert socios.obtener(escenario.socio['id_socio'])['estado'] == 'HABILITADO'


# 3. Controlar fechas de vencimiento ---------------------------------------------
def test_el_proceso_marca_vencidos_y_avisa_antes_del_vencimiento(escenario):
    s = escenario.s
    prestamo = escenario.prestamo_entregado()
    assert prestamo['fecha_vencimiento'] == '2026-09-16'
    reloj.fijar(reloj.ahora().replace(day=15))
    assert s.vencimientos.procesar()['avisos_por_vencer'] == 1
    assert s.vencimientos.procesar()['avisos_por_vencer'] == 0  # no repite el aviso
    reloj.fijar(reloj.ahora().replace(day=17))
    resumen = s.vencimientos.procesar()
    assert resumen['prestamos_vencidos'] == 1
    assert s.prestamos.obtener(prestamo['id_prestamo'])['estado'] == 'VENCIDO'
    tipos = [n['tipo'] for n in s.notificaciones.listar({'id_socio': escenario.socio['id_socio']})]
    assert tipos == ['VENCIDO', 'VENCIMIENTO_PROXIMO', 'LISTO_PARA_RETIRO']


# 4. Mantener la trazabilidad del remito en todo el trayecto ------------------------
def test_cada_paso_del_remito_queda_en_el_historial_con_sede_y_empleado(escenario):
    remito = escenario.llevar_a_destino(escenario.remito_envio(escenario.prestamo_interbibliotecario()))
    pasos = [(h['estado_anterior'], h['estado_nuevo'], h['sede'], h['empleado']) for h in remito['historial']]
    assert pasos == [
        (None, 'GENERADO', 'Centro', 'log_centro Prueba'),
        ('GENERADO', 'EMPAQUETADO', 'Centro', 'log_centro Prueba'),
        ('EMPAQUETADO', 'DESPACHADO', 'Centro', 'log_centro Prueba'),
        ('DESPACHADO', 'ARRIBADO', 'Norte', 'log_norte Prueba'),
        ('ARRIBADO', 'RECIBIDO_CONFORME', 'Norte', 'log_norte Prueba'),
    ]


def test_solo_la_logistica_de_la_sede_correspondiente_registra_cada_paso(escenario):
    remito = escenario.remito_envio(escenario.prestamo_interbibliotecario())
    with pytest.raises(ReglaNegocio) as error:
        escenario.s.remitos.empaquetar(remito['id_remito'], {}, escenario.log_norte)
    assert codigo_de(error) == 'SEDE_INCORRECTA'


def test_una_transicion_invalida_no_deja_rastro(escenario):
    remito = escenario.remito_envio(escenario.prestamo_interbibliotecario())
    with pytest.raises(ReglaNegocio) as error:
        escenario.s.remitos.despachar(remito['id_remito'], {}, escenario.log_centro)  # falta empaquetar
    assert codigo_de(error) == 'TRANSICION_INVALIDA'
    assert len(escenario.s.remitos.historial(remito['id_remito'])) == 1


# 5. Evitar duplicados (socios, catálogo, ejemplares) ------------------------------
def test_no_se_duplican_socios_por_documento_ni_por_email(escenario):
    socios = escenario.s.socios
    base = {'tipo_documento': 'DNI', 'nombre': 'X', 'apellido': 'Y', 'id_sede_alta': escenario.norte['id_sede']}
    with pytest.raises(Duplicado):
        socios.crear(dict(base, nro_documento='30111222', email='nuevo@mail.com'))
    with pytest.raises(Duplicado):
        socios.crear(dict(base, nro_documento='99999999', email='ANA@mail.com'))


def test_no_se_duplica_un_libro_aunque_el_isbn_tenga_otro_formato(escenario):
    with pytest.raises(Duplicado):
        escenario.s.catalogo.crear_libro({
            'isbn': '978-950-07-0000-1', 'titulo': 'Otra edición', 'id_editorial': 1, 'id_categoria': 1,
            'autores': [1]})


def test_no_se_duplica_un_codigo_de_inventario(escenario):
    with pytest.raises(Duplicado):
        escenario.nuevo_ejemplar('cen-001', escenario.norte)


def test_un_socio_no_reserva_dos_veces_el_mismo_libro(escenario):
    reservas = escenario.s.reservas
    datos = {'id_socio': escenario.socio['id_socio'], 'id_libro': escenario.libro['id_libro']}
    reservas.crear(datos, escenario.bib_norte)
    with pytest.raises(ReglaNegocio) as error:
        reservas.crear(datos, escenario.bib_norte)
    assert codigo_de(error) == 'RESERVA_DUPLICADA'


# 6. No prestar ejemplares que no pertenezcan a la sede de origen --------------------
def test_el_ejemplar_debe_pertenecer_a_la_sede_de_origen(escenario):
    with pytest.raises(ReglaNegocio) as error:
        escenario.s.prestamos.registrar({
            'id_socio': escenario.socio['id_socio'], 'id_ejemplar': escenario.ejemplar['id_ejemplar'],
            'id_sede_origen': escenario.norte['id_sede']}, escenario.bib_norte)
    assert codigo_de(error) == 'EJEMPLAR_NO_PERTENECE_A_SEDE'


# 7. No iniciar préstamos, reservas ni envíos hacia o desde una sede de baja ---------
@pytest.fixture
def sur_de_baja(escenario):
    sur = escenario.sede('Sur')
    escenario.s.sedes.dar_de_baja(sur['id_sede'], {'motivo': 'Cierre por obras'})
    return sur


def test_no_hay_prestamos_hacia_una_sede_de_baja(escenario, sur_de_baja):
    with pytest.raises(ReglaNegocio) as error:
        escenario.s.prestamos.registrar({'id_socio': escenario.socio['id_socio'],
                                         'id_ejemplar': escenario.ejemplar['id_ejemplar'],
                                         'id_sede_destino': sur_de_baja['id_sede']}, escenario.bib_norte)
    assert codigo_de(error) == 'SEDE_DADA_DE_BAJA'


def test_no_hay_reservas_con_retiro_en_una_sede_de_baja(escenario, sur_de_baja):
    with pytest.raises(ReglaNegocio) as error:
        escenario.s.reservas.crear({'id_socio': escenario.socio['id_socio'], 'id_libro': escenario.libro['id_libro'],
                                    'id_sede_retiro': sur_de_baja['id_sede']}, escenario.bib_norte)
    assert codigo_de(error) == 'SEDE_DADA_DE_BAJA'


def test_no_hay_remitos_hacia_una_sede_de_baja(escenario, sur_de_baja):
    prestamo = escenario.prestamo_interbibliotecario()
    with pytest.raises(ReglaNegocio) as error:
        escenario.s.remitos.crear({'id_sede_destino': sur_de_baja['id_sede'],
                                   'prestamos': [prestamo['id_prestamo']]}, escenario.log_centro)
    assert codigo_de(error) == 'SEDE_DADA_DE_BAJA'


def test_no_se_despacha_si_la_sede_destino_se_dio_de_baja(escenario):
    remito = escenario.remito_envio(escenario.prestamo_interbibliotecario())
    escenario.s.remitos.empaquetar(remito['id_remito'], {}, escenario.log_centro)
    # Se fuerza la baja directamente: el servicio de sedes no la permite con operaciones abiertas.
    escenario.s.daos['SedeDAO'].dar_de_baja(escenario.norte['id_sede'], '2026-09-01', 'Prueba')
    with pytest.raises(ReglaNegocio) as error:
        escenario.s.remitos.despachar(remito['id_remito'], {}, escenario.log_centro)
    assert codigo_de(error) == 'SEDE_DADA_DE_BAJA'


def test_una_sede_con_operaciones_abiertas_no_se_puede_dar_de_baja(escenario):
    escenario.prestamo_interbibliotecario()
    with pytest.raises(ReglaNegocio) as error:
        escenario.s.sedes.dar_de_baja(escenario.norte['id_sede'], {'motivo': 'Cierre'})
    assert codigo_de(error) == 'SEDE_CON_OPERACIONES_ABIERTAS'
