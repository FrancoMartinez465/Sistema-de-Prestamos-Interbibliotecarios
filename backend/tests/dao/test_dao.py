"""Capa DAO contra SQLite real (archivo temporal)."""
import pytest

from dao import EditorialDAO, HistorialEstadoRemitoDAO, PrestamoDAO, SedeDAO, SocioDAO
from dao.base import DAO
from database.conexion import transaccion
from excepciones import DatosInvalidos, Duplicado

SEDE = {'nombre': 'Centro', 'calle': 'A', 'numero': '1', 'localidad': 'Córdoba', 'provincia': 'Córdoba',
        'telefono': '351', 'email': 'centro@red.org', 'fecha_alta': '2026-09-01'}


def test_todos_los_dao_cumplen_la_interfaz(servicios):
    assert len(servicios.daos) == 20
    assert all(isinstance(dao, DAO) for dao in servicios.daos.values())


def test_la_interfaz_dao_no_se_puede_instanciar():
    with pytest.raises(TypeError):
        DAO()


def test_crear_y_obtener_por_id(db_path):
    dao = SedeDAO(db_path)
    id_sede = dao.crear(SEDE)
    sede = dao.obtener_por_id(id_sede)
    assert sede['nombre'] == 'Centro'
    assert sede['estado'] == 'ACTIVA'
    assert dao.obtener_por_id(999) is None


def test_un_valor_unico_repetido_se_traduce_a_duplicado(db_path):
    dao = SedeDAO(db_path)
    dao.crear(SEDE)
    with pytest.raises(Duplicado) as error:
        dao.crear(dict(SEDE, email='otro@red.org'))
    assert 'sede.nombre' in error.value.mensaje


def test_una_clave_foranea_inexistente_se_traduce_a_datos_invalidos(db_path):
    with pytest.raises(DatosInvalidos) as error:
        SocioDAO(db_path).crear({
            'nro_socio': 'S-1', 'tipo_documento': 'DNI', 'nro_documento': '1', 'nombre': 'A',
            'apellido': 'B', 'email': 'a@b.co', 'id_sede_alta': 999, 'fecha_alta': '2026-09-01'})
    assert error.value.codigo == 'REFERENCIA_INEXISTENTE'


def test_un_valor_fuera_del_check_se_rechaza(db_path):
    dao = SedeDAO(db_path)
    id_sede = dao.crear(SEDE)
    with pytest.raises(DatosInvalidos) as error:
        dao.actualizar(id_sede, {'estado': 'CERRADA'})
    assert error.value.codigo == 'VALOR_NO_PERMITIDO'


def test_actualizar_ignora_columnas_fuera_de_la_lista_blanca(db_path):
    dao = SedeDAO(db_path)
    id_sede = dao.crear(SEDE)
    assert dao.actualizar(id_sede, {'id_sede': 50, 'fecha_alta': '1900-01-01'}) == 0
    assert dao.obtener_por_id(id_sede)['fecha_alta'] == '2026-09-01'


def test_la_transaccion_compartida_deshace_todo_si_algo_falla(db_path):
    editoriales = EditorialDAO(db_path)
    with pytest.raises(Duplicado):
        with transaccion(db_path) as cx:
            editoriales.crear({'nombre': 'Planeta'}, cx)
            editoriales.crear({'nombre': 'Emecé'}, cx)
            editoriales.crear({'nombre': 'Planeta'}, cx)  # falla: deshace las anteriores
    assert editoriales.listar() == []


def test_la_transaccion_compartida_confirma_todo_junto(db_path):
    editoriales = EditorialDAO(db_path)
    with transaccion(db_path) as cx:
        editoriales.crear({'nombre': 'Planeta'}, cx)
        editoriales.crear({'nombre': 'Emecé'}, cx)
    assert [e['nombre'] for e in editoriales.listar()] == ['Emecé', 'Planeta']


def test_el_historial_del_remito_es_inmutable(escenario, db_path):
    remito = escenario.remito_envio(escenario.prestamo_interbibliotecario())
    historial = HistorialEstadoRemitoDAO(db_path)
    with pytest.raises(DatosInvalidos):
        historial._ejecutar('UPDATE historial_estado_remito SET estado_nuevo = ?', ('ANULADO',))
    with pytest.raises(DatosInvalidos):
        historial._ejecutar('DELETE FROM historial_estado_remito')
    assert len(historial.listar(id_remito=remito['id_remito'])) == 1


def test_un_prestamo_local_no_puede_tener_sedes_distintas(escenario, db_path):
    with pytest.raises(DatosInvalidos):
        PrestamoDAO(db_path).crear({
            'nro_prestamo': 'P-X', 'tipo': 'LOCAL', 'id_socio': escenario.socio['id_socio'],
            'id_ejemplar': escenario.ejemplar['id_ejemplar'], 'id_sede_origen': escenario.centro['id_sede'],
            'id_sede_destino': escenario.norte['id_sede'], 'id_empleado': escenario.admin['id_empleado'],
            'fecha_solicitud': '2026-09-01 10:00:00'})


def test_un_ejemplar_no_puede_estar_en_dos_prestamos_abiertos(escenario, db_path):
    escenario.prestamo_interbibliotecario()
    with pytest.raises(Duplicado):
        PrestamoDAO(db_path).crear({
            'nro_prestamo': 'P-X', 'tipo': 'LOCAL', 'id_socio': escenario.socio2['id_socio'],
            'id_ejemplar': escenario.ejemplar['id_ejemplar'], 'id_sede_origen': escenario.centro['id_sede'],
            'id_sede_destino': escenario.centro['id_sede'], 'id_empleado': escenario.admin['id_empleado'],
            'fecha_solicitud': '2026-09-01 10:00:00'})


def test_numeros_correlativos(escenario, db_path):
    assert PrestamoDAO(db_path).siguiente_numero() == 'P-000001'
    escenario.prestamo_interbibliotecario()
    assert PrestamoDAO(db_path).siguiente_numero() == 'P-000002'
