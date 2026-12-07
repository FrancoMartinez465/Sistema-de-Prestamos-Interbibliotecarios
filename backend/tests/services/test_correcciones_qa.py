"""Una prueba por cada hallazgo de docs/QA_REPORTE_HALLAZGOS.md.

Cada prueba reproduce el ataque del reporte y verifica que ahora se rechaza
(o que el comportamiento es el esperado).
"""
import sqlite3
import threading
from decimal import Decimal

import pytest

import config
import reloj
from database.inicializar import EsquemaDesactualizado, crear_esquema
from excepciones import DatosInvalidos, Duplicado, NoEncontrado, ReglaNegocio
from patrones.estrategias_multa import DatosDevolucion, MultaPorAtraso, a_centavos, pesos
from services import validaciones as v

PASSWORD = 'clave-de-prueba'  # la del escenario de conftest.py


def codigo_de(error):
    return error.value.codigo


def prestamo_local_entregado(escenario, ejemplar=None, socio=None):
    return escenario.s.prestamos.registrar({'id_socio': (socio or escenario.socio)['id_socio'],
                                            'id_ejemplar': (ejemplar or escenario.ejemplar)['id_ejemplar'],
                                            'entregar_ahora': True}, escenario.bib_centro)


def multa_pendiente(escenario):
    prestamo = prestamo_local_entregado(escenario)
    reloj.avanzar(days=config.DIAS_PRESTAMO + 2)
    devolucion = escenario.s.devoluciones.registrar(prestamo['id_prestamo'], {'estado_fisico_devuelto': 'BUENO'},
                                                    escenario.bib_centro)
    return devolucion['multas']


# QA-01 ------------------------------------------------------------------------
def test_qa01_diez_pagos_simultaneos_de_la_misma_multa_solo_uno_gana(escenario):
    multa = multa_pendiente(escenario)[0]
    resultados = []
    barrera = threading.Barrier(10)

    def pagar():
        barrera.wait()
        try:
            escenario.s.multas.pagar(multa['id_multa'])
            resultados.append('pagada')
        except ReglaNegocio as error:
            resultados.append(error.codigo)

    hilos = [threading.Thread(target=pagar) for _ in range(10)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()
    assert resultados.count('pagada') == 1
    assert resultados.count('MULTA_NO_PENDIENTE') == 9


# QA-02 ------------------------------------------------------------------------
def test_qa02_prestamo_desde_reserva_con_otro_ejemplar_se_rechaza(escenario):
    s = escenario.s
    reserva = s.reservas.crear({'id_socio': escenario.socio['id_socio'], 'id_libro': escenario.libro['id_libro']},
                               escenario.bib_norte)
    otro = escenario.ejemplar2 if reserva['id_ejemplar_asignado'] == escenario.ejemplar['id_ejemplar'] \
        else escenario.ejemplar
    with pytest.raises(ReglaNegocio) as error:
        s.prestamos.registrar({'id_socio': escenario.socio['id_socio'], 'id_reserva': reserva['id_reserva'],
                               'id_ejemplar': otro['id_ejemplar']}, escenario.bib_norte)
    assert codigo_de(error) == 'RESERVA_EJEMPLAR_DISTINTO'
    assert s.reservas.obtener(reserva['id_reserva'])['estado'] == 'ASIGNADA'
    assert s.ejemplares.obtener(otro['id_ejemplar'])['estado_circulacion'] == 'DISPONIBLE'


# QA-03 ------------------------------------------------------------------------
def test_qa03_el_admin_no_puede_cambiarse_el_rol(escenario):
    with pytest.raises(ReglaNegocio) as error:
        escenario.s.usuarios.actualizar(escenario.admin['id_empleado'], {'rol': 'BIBLIOTECARIO'}, escenario.admin)
    assert codigo_de(error) == 'NO_PUEDE_CAMBIAR_SU_ROL'


def test_qa03_no_se_puede_dejar_el_sistema_sin_administradores(escenario):
    with pytest.raises(ReglaNegocio) as error:
        escenario.s.usuarios.actualizar(escenario.admin['id_empleado'], {'rol': 'LOGISTICA'}, escenario.bib_centro)
    assert codigo_de(error) == 'ULTIMO_ADMINISTRADOR'
    with pytest.raises(ReglaNegocio):
        escenario.s.usuarios.actualizar(escenario.admin['id_empleado'], {'activo': False}, escenario.bib_centro)


def test_qa03_con_otro_admin_activo_si_se_puede_cambiar_el_rol(escenario):
    otro = escenario.empleado('ADMIN', escenario.centro, 'admin2')
    actualizado = escenario.s.usuarios.actualizar(otro['id_empleado'], {'rol': 'LOGISTICA'}, escenario.admin)
    assert actualizado['rol'] == 'LOGISTICA'


# QA-04 ------------------------------------------------------------------------
def test_qa04_no_se_da_de_baja_una_sede_con_reservas_activas(escenario):
    sur = escenario.sede('Sur')
    escenario.s.reservas.crear({'id_socio': escenario.socio['id_socio'], 'id_libro': escenario.libro['id_libro'],
                                'id_sede_retiro': sur['id_sede']}, escenario.bib_norte)
    with pytest.raises(ReglaNegocio) as error:
        escenario.s.sedes.dar_de_baja(sur['id_sede'], {'motivo': 'Cierre'})
    assert 'reserva' in error.value.mensaje


def test_qa04_no_se_da_de_baja_una_sede_con_ejemplares_ajenos_o_propios_fuera(escenario):
    sur = escenario.sede('Sur')
    bib_sur = escenario.empleado('BIBLIOTECARIO', sur, 'bib_sur')
    prestamo = prestamo_local_entregado(escenario)
    escenario.s.devoluciones.registrar(prestamo['id_prestamo'], {'estado_fisico_devuelto': 'BUENO'}, bib_sur)
    with pytest.raises(ReglaNegocio) as error:
        escenario.s.sedes.dar_de_baja(sur['id_sede'], {'motivo': 'Cierre'})
    assert 'otras sedes' in error.value.mensaje
    with pytest.raises(ReglaNegocio) as error:
        escenario.s.sedes.dar_de_baja(escenario.centro['id_sede'], {'motivo': 'Cierre'})
    assert 'propios en otras sedes' in error.value.mensaje


# QA-06 ------------------------------------------------------------------------
def test_qa06_solo_la_sede_de_retiro_entrega_el_prestamo(escenario):
    prestamo = escenario.prestamo_interbibliotecario()
    escenario.llevar_a_destino(escenario.remito_envio(prestamo))
    with pytest.raises(ReglaNegocio) as error:
        escenario.s.prestamos.entregar(prestamo['id_prestamo'], escenario.bib_centro)
    assert codigo_de(error) == 'SEDE_INCORRECTA'
    assert escenario.s.prestamos.entregar(prestamo['id_prestamo'], escenario.bib_norte)['estado'] == 'ACTIVO'


def test_qa06_la_devolucion_no_puede_declarar_otra_sede(escenario):
    prestamo = prestamo_local_entregado(escenario)
    with pytest.raises(ReglaNegocio) as error:
        escenario.s.devoluciones.registrar(prestamo['id_prestamo'], {'estado_fisico_devuelto': 'BUENO',
                                                                     'id_sede_recepcion': escenario.norte['id_sede']},
                                           escenario.bib_centro)
    assert codigo_de(error) == 'SEDE_INCORRECTA'


# QA-07 ------------------------------------------------------------------------
def test_qa07_el_prestamo_desde_reserva_respeta_la_sede_de_retiro(escenario):
    s = escenario.s
    reserva = s.reservas.crear({'id_socio': escenario.socio['id_socio'], 'id_libro': escenario.libro['id_libro'],
                                'id_sede_retiro': escenario.norte['id_sede']}, escenario.bib_norte)
    with pytest.raises(ReglaNegocio) as error:
        s.prestamos.registrar({'id_socio': escenario.socio['id_socio'], 'id_reserva': reserva['id_reserva'],
                               'id_sede_destino': escenario.centro['id_sede']}, escenario.bib_centro)
    assert codigo_de(error) == 'RESERVA_SEDE_DISTINTA'
    prestamo = s.prestamos.registrar({'id_socio': escenario.socio['id_socio'], 'id_reserva': reserva['id_reserva']},
                                     escenario.bib_centro)
    assert prestamo['sede_destino'] == 'Norte'


# QA-08 ------------------------------------------------------------------------
def test_qa08_se_puede_cancelar_un_prestamo_listo_para_retirar(escenario):
    s = escenario.s
    prestamo = escenario.prestamo_interbibliotecario()
    escenario.llevar_a_destino(escenario.remito_envio(prestamo))
    cancelado = s.prestamos.cancelar(prestamo['id_prestamo'], escenario.bib_norte)
    assert cancelado['estado'] == 'CANCELADO'
    ejemplar = s.ejemplares.obtener(escenario.ejemplar['id_ejemplar'])
    assert (ejemplar['estado_circulacion'], ejemplar['sede_actual']) == ('PENDIENTE_RETORNO', 'Norte')
    tipos = [n['tipo'] for n in s.notificaciones.listar({'id_socio': escenario.socio['id_socio']})]
    assert tipos[0] == 'PRESTAMO_CANCELADO'


def test_qa08_un_prestamo_no_retirado_a_tiempo_se_cancela_solo(escenario):
    s = escenario.s
    prestamo = escenario.prestamo_interbibliotecario()
    escenario.llevar_a_destino(escenario.remito_envio(prestamo))
    reloj.avanzar(days=config.DIAS_RETIRO_PRESTAMO - 1)
    assert s.vencimientos.procesar()['prestamos_no_retirados'] == 0
    reloj.avanzar(days=2)
    assert s.vencimientos.procesar()['prestamos_no_retirados'] == 1
    assert s.prestamos.obtener(prestamo['id_prestamo'])['estado'] == 'CANCELADO'


# QA-09 ------------------------------------------------------------------------
@pytest.mark.parametrize('valor', ['false', 'true', 0, 1, 'no'])
def test_qa09_los_booleanos_deben_ser_true_o_false(valor):
    with pytest.raises(DatosInvalidos) as error:
        v.booleano({'campo': valor}, 'campo')
    assert codigo_de(error) == 'TIPO_INVALIDO'


def test_qa09_entregar_ahora_en_texto_se_rechaza(escenario):
    with pytest.raises(DatosInvalidos):
        escenario.s.prestamos.registrar({'id_socio': escenario.socio['id_socio'],
                                         'id_ejemplar': escenario.ejemplar['id_ejemplar'],
                                         'entregar_ahora': 'false'}, escenario.bib_centro)
    with pytest.raises(DatosInvalidos):
        escenario.s.usuarios.actualizar(escenario.bib_norte['id_empleado'], {'activo': 'false'}, escenario.admin)


# QA-10 ------------------------------------------------------------------------
@pytest.mark.parametrize('crear', [
    lambda s: s.catalogo.crear_autor({'nombre': 'julio', 'apellido': 'CORTÁZAR'}),
    lambda s: s.catalogo.crear_autor({'nombre': 'Julio', 'apellido': 'Cortazar'}),
    lambda s: s.catalogo.crear_autor({'nombre': ' JULIO ', 'apellido': 'cortázar'}),
    lambda s: s.catalogo.crear_editorial({'nombre': 'SUDAMERICANA'}),
    lambda s: s.catalogo.crear_categoria({'nombre': 'novela'}),
])
def test_qa10_no_se_duplica_el_catalogo_por_mayusculas(escenario, crear):
    with pytest.raises(Duplicado):
        crear(escenario.s)


def test_qa10_no_se_duplica_una_sede_ni_un_usuario_por_mayusculas(escenario):
    with pytest.raises(Duplicado):
        escenario.sede('CENTRO')
    with pytest.raises(Duplicado):
        escenario.empleado('LOGISTICA', escenario.centro, 'BIB_NORTE')


def test_qa10_el_documento_se_normaliza(escenario):
    with pytest.raises(Duplicado):
        escenario.nuevo_socio('30.111.222', 'otra@mail.com')
    nuevo = escenario.nuevo_socio('40-555-666', 'nuevo@mail.com')
    assert nuevo['nro_documento'] == '40555666'


# QA-11 ------------------------------------------------------------------------
def test_qa11_los_textos_tienen_largo_maximo(escenario):
    with pytest.raises(DatosInvalidos) as error:
        escenario.s.catalogo.crear_editorial({'nombre': 'X' * 201})
    assert codigo_de(error) == 'TEXTO_DEMASIADO_LARGO'


# QA-13 y QA-14 -----------------------------------------------------------------
@pytest.mark.parametrize('valor, codigo', [
    (3.99, 'TIPO_INVALIDO'), (3.0, 'TIPO_INVALIDO'), ('3.5', 'TIPO_INVALIDO'), ('abc', 'TIPO_INVALIDO'),
    (True, 'TIPO_INVALIDO'), (10 ** 30, 'VALOR_FUERA_DE_RANGO'),
])
def test_qa13_qa14_enteros_invalidos(valor, codigo):
    with pytest.raises(DatosInvalidos) as error:
        v.entero({'id': valor}, 'id')
    assert codigo_de(error) == codigo


@pytest.mark.parametrize('valor', [3, '3', ' 3 '])
def test_qa13_enteros_validos(valor):
    assert v.entero({'id': valor}, 'id') == 3


def test_qa14_un_id_enorme_no_existe(servicios):
    with pytest.raises(NoEncontrado):
        servicios.daos['SocioDAO'].obtener_por_id(10 ** 30)


# QA-15 y QA-16 -----------------------------------------------------------------
def test_qa15_un_usuario_inexistente_tambien_verifica_un_hash(escenario, monkeypatch):
    llamadas = []
    import services.auth as auth
    original = auth.check_password_hash
    monkeypatch.setattr(auth, 'check_password_hash', lambda h, p: llamadas.append(h) or original(h, p))
    with pytest.raises(Exception):
        escenario.s.auth.login({'username': 'no_existe', 'password': 'x'})
    assert llamadas == [auth._HASH_FICTICIO]


def test_qa16_el_login_no_distingue_mayusculas(escenario):
    sesion, _ = escenario.s.auth.login({'username': 'BIB_Norte', 'password': PASSWORD})
    assert sesion['username'] == 'bib_norte'


# QA-18 ------------------------------------------------------------------------
def test_qa18_no_se_superponen_franjas_horarias(escenario):
    sedes = escenario.s.sedes
    sedes.agregar_horario(escenario.centro['id_sede'], {'dia_semana': 'LUN', 'hora_apertura': '08:00',
                                                         'hora_cierre': '12:00'})
    with pytest.raises(ReglaNegocio) as error:
        sedes.agregar_horario(escenario.centro['id_sede'], {'dia_semana': 'LUN', 'hora_apertura': '11:00',
                                                             'hora_cierre': '13:00'})
    assert codigo_de(error) == 'HORARIO_SUPERPUESTO'
    contiguo = sedes.agregar_horario(escenario.centro['id_sede'], {'dia_semana': 'LUN', 'hora_apertura': '12:00',
                                                                    'hora_cierre': '16:00'})
    assert len(contiguo) == 2


# QA-19 ------------------------------------------------------------------------
def test_qa19_fechas_imposibles(escenario):
    with pytest.raises(DatosInvalidos) as error:
        escenario.s.socios.crear({'tipo_documento': 'DNI', 'nro_documento': '1', 'nombre': 'F', 'apellido': 'F',
                                  'email': 'f@x.com', 'fecha_nacimiento': '2099-01-01',
                                  'id_sede_alta': escenario.norte['id_sede']})
    assert codigo_de(error) == 'FECHA_FUERA_DE_RANGO'
    with pytest.raises(DatosInvalidos):
        escenario.s.catalogo.actualizar_libro(escenario.libro['id_libro'], {'anio_edicion': reloj.hoy().year + 1})


# QA-20 ------------------------------------------------------------------------
@pytest.mark.parametrize('texto', ['%', '_', '\\'])
def test_qa20_los_comodines_se_buscan_en_forma_literal(escenario, texto):
    assert escenario.s.socios.listar({'texto': texto}) == []
    assert escenario.s.catalogo.listar_libros({'texto': texto}) == []


# QA-21 ------------------------------------------------------------------------
def test_qa21_la_lista_muestra_el_estado_real_del_socio(escenario):
    socios = escenario.s.socios
    socios.inhabilitar(escenario.socio['id_socio'], {'fecha_hasta': '2026-09-02'})
    reloj.avanzar(days=3)  # la sanción venció, pero todavía no corrió el proceso de vencimientos
    fila = next(s for s in socios.listar({}) if s['id_socio'] == escenario.socio['id_socio'])
    assert fila['estado'] == 'INHABILITADO'           # dato guardado, desactualizado
    assert fila['estado_efectivo'] == 'HABILITADO'    # lo que muestra la interfaz
    assert escenario.socio['id_socio'] in [s['id_socio'] for s in socios.listar({'estado': 'HABILITADO'})]


# QA-22 ------------------------------------------------------------------------
def test_qa22_se_avisa_al_socio_si_su_prestamo_se_cancela_por_una_incidencia(escenario):
    prestamo = escenario.prestamo_interbibliotecario()
    remito = escenario.remito_envio(prestamo)
    escenario.llevar_a_destino(remito, recepciones=[{'id_detalle': remito['detalles'][0]['id_detalle'],
                                                     'estado_recepcion': 'DANIADO'}])
    avisos = escenario.s.notificaciones.listar({'id_socio': escenario.socio['id_socio']})
    assert avisos[0]['tipo'] == 'PRESTAMO_CANCELADO'
    assert 'dañado' in avisos[0]['mensaje']


# QA-23 ------------------------------------------------------------------------
def test_qa23_si_falla_un_aviso_la_operacion_igual_se_completa(escenario, monkeypatch):
    def romper(*args, **kwargs):
        raise sqlite3.OperationalError('database is locked')
    monkeypatch.setattr(escenario.s.daos['NotificacionDAO'], 'crear', romper)
    prestamo = escenario.prestamo_interbibliotecario()
    remito = escenario.llevar_a_destino(escenario.remito_envio(prestamo))
    assert remito['estado_actual'] == 'RECIBIDO_CONFORME'
    assert escenario.s.prestamos.obtener(prestamo['id_prestamo'])['estado'] == 'LISTO_PARA_RETIRO'


# QA-24 ------------------------------------------------------------------------
def test_qa24_los_montos_son_exactos(monkeypatch):
    monkeypatch.setattr(config, 'MULTA_POR_DIA_ATRASO', 0.1)
    monto = MultaPorAtraso().calcular(DatosDevolucion(3, 'BUENO'))
    assert monto == Decimal('0.30')          # con float: 0.30000000000000004
    assert a_centavos(monto) == 30
    assert pesos(0.1) + pesos(0.2) == pesos(0.3)


def test_qa24_la_multa_se_guarda_en_centavos(escenario, db_path):
    multa = multa_pendiente(escenario)[0]
    centavos = sqlite3.connect(db_path).execute('SELECT monto_centavos FROM multa WHERE id_multa = ?',
                                                (multa['id_multa'],)).fetchone()[0]
    assert centavos == int(config.MULTA_POR_DIA_ATRASO * 2 * 100)
    assert multa['monto'] == config.MULTA_POR_DIA_ATRASO * 2


# Versión del esquema ----------------------------------------------------------
def test_una_base_de_la_version_anterior_pide_recrearse(tmp_path):
    ruta = str(tmp_path / 'vieja.db')
    cx = sqlite3.connect(ruta)
    cx.execute('CREATE TABLE sede (id_sede INTEGER PRIMARY KEY)')
    cx.commit()
    cx.close()
    with pytest.raises(EsquemaDesactualizado):
        crear_esquema(ruta)
