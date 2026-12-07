"""Capa HTTP: sesión, permisos por rol, formato de errores y un flujo completo."""
import pytest

PASSWORD = 'clave-de-prueba'  # la misma que usa el escenario de conftest.py


def error(respuesta):
    return respuesta.get_json()['error']['codigo']


# ------------------------------------------------------------------- sesión
def test_sin_sesion_responde_401(cliente):
    respuesta = cliente.get('/api/sedes')
    assert respuesta.status_code == 401
    assert error(respuesta) == 'SESION_REQUERIDA'


def test_login_con_credenciales_incorrectas(cliente):
    respuesta = cliente.post('/api/auth/login', json={'username': 'admin', 'password': 'incorrecta'})
    assert respuesta.status_code == 401
    assert error(respuesta) == 'CREDENCIALES_INVALIDAS'


def test_login_me_y_logout(login):
    cliente = login('bib_norte')
    datos = cliente.get('/api/auth/me').get_json()
    assert (datos['rol'], datos['sede']) == ('BIBLIOTECARIO', 'Norte')
    assert 'password_hash' not in datos
    assert cliente.post('/api/auth/logout').status_code == 204
    assert cliente.get('/api/auth/me').status_code == 401


def test_un_usuario_desactivado_pierde_la_sesion(login, escenario):
    cliente = login('bib_norte')
    escenario.s.usuarios.actualizar(escenario.bib_norte['id_empleado'], {'activo': False}, escenario.admin)
    assert cliente.get('/api/sedes').status_code == 401


def test_cambio_de_password(login):
    cliente = login('log_norte')
    respuesta = cliente.put('/api/auth/password', json={'password_actual': PASSWORD, 'password_nueva': 'nueva-clave'})
    assert respuesta.status_code == 204
    cliente.post('/api/auth/logout')
    assert cliente.post('/api/auth/login', json={'username': 'log_norte', 'password': 'nueva-clave'}).status_code == 200


# --------------------------------------------------------- matriz de permisos
@pytest.mark.parametrize('usuario, metodo, ruta, esperado', [
    ('bib_norte', 'post', '/api/usuarios', 403),
    ('log_centro', 'post', '/api/sedes', 403),
    ('admin', 'post', '/api/prestamos', 403),
    ('log_centro', 'post', '/api/prestamos', 403),
    ('bib_norte', 'post', '/api/remitos', 403),
    ('admin', 'post', '/api/remitos', 403),
    ('log_centro', 'post', '/api/socios', 403),
    ('log_centro', 'post', '/api/libros', 403),
    ('bib_norte', 'get', '/api/reportes/envios-incidencias', 403),
    ('log_centro', 'get', '/api/reportes/prestamos-activos', 403),
    ('log_centro', 'post', '/api/vencimientos/procesar', 403),
    ('admin', 'get', '/api/reportes/movimiento-sedes', 200),
    ('admin', 'get', '/api/reportes/vencidos-multas', 200),
    ('bib_norte', 'get', '/api/reportes/prestamos-activos', 200),
    ('log_centro', 'get', '/api/reportes/envios-incidencias', 200),
    ('log_centro', 'get', '/api/prestamos', 200),
    ('admin', 'post', '/api/vencimientos/procesar', 200),
])
def test_matriz_de_permisos(login, usuario, metodo, ruta, esperado):
    cliente = login(usuario)
    respuesta = getattr(cliente, metodo)(ruta, json={})
    assert respuesta.status_code == esperado


# --------------------------------------------------------------- errores
def test_formato_de_errores(login):
    cliente = login('admin')
    faltan = cliente.post('/api/sedes', json={'nombre': 'Sur'})
    assert faltan.status_code == 400 and error(faltan) == 'CAMPOS_OBLIGATORIOS'
    assert error(cliente.post('/api/sedes', data='{roto', content_type='application/json')) == 'JSON_INVALIDO'
    assert cliente.get('/api/socios/999').status_code == 404
    assert error(cliente.get('/api/no-existe')) == 'RECURSO_INEXISTENTE'
    assert cliente.delete('/api/sedes').status_code == 405
    duplicada = cliente.post('/api/editoriales', json={'nombre': 'Sudamericana'})
    assert duplicada.status_code == 409 and error(duplicada) == 'REGISTRO_DUPLICADO'


# ------------------------------------------------------- flujo completo por HTTP
def test_prestamo_interbibliotecario_por_http(escenario, cliente):
    def como(usuario):
        cliente.post('/api/auth/logout')
        cliente.post('/api/auth/login', json={'username': usuario, 'password': PASSWORD})
        return cliente

    respuesta = como('bib_norte').post('/api/prestamos', json={
        'id_socio': escenario.socio['id_socio'], 'id_ejemplar': escenario.ejemplar['id_ejemplar']})
    assert respuesta.status_code == 201
    prestamo = respuesta.get_json()

    remito = como('log_centro').post('/api/remitos', json={
        'id_sede_destino': escenario.norte['id_sede'], 'prestamos': [prestamo['id_prestamo']]}).get_json()
    for operacion in ('empaquetar', 'despachar'):
        assert cliente.post(f'/api/remitos/{remito["id_remito"]}/{operacion}', json={}).status_code == 200
    # La logística de origen no puede registrar la recepción.
    otra_sede = cliente.post(f'/api/remitos/{remito["id_remito"]}/arribar', json={})
    assert otra_sede.status_code == 409 and error(otra_sede) == 'SEDE_INCORRECTA'

    como('log_norte')
    cliente.post(f'/api/remitos/{remito["id_remito"]}/arribar', json={})
    recibido = cliente.post(f'/api/remitos/{remito["id_remito"]}/recibir', json={'recepciones': []}).get_json()
    assert recibido['estado_actual'] == 'RECIBIDO_CONFORME'
    assert len(cliente.get(f'/api/remitos/{remito["id_remito"]}/historial').get_json()) == 5
    invalida = cliente.post(f'/api/remitos/{remito["id_remito"]}/anular', json={})
    assert invalida.status_code == 409  # la sede no corresponde o el estado no lo admite
    assert cliente.post(f'/api/remitos/{remito["id_remito"]}/volar', json={}).status_code == 404

    entregado = como('bib_norte').post(f'/api/prestamos/{prestamo["id_prestamo"]}/entregar').get_json()
    assert entregado['estado'] == 'ACTIVO'
    notificaciones = cliente.get(f'/api/notificaciones?id_socio={escenario.socio["id_socio"]}').get_json()
    assert [n['tipo'] for n in notificaciones] == ['LISTO_PARA_RETIRO']
    devolucion = cliente.post(f'/api/prestamos/{prestamo["id_prestamo"]}/devolucion',
                              json={'estado_fisico_devuelto': 'BUENO'})
    assert devolucion.status_code == 201


def test_disponibilidad(login, escenario):
    filas = login('log_centro').get(f'/api/disponibilidad?id_libro={escenario.libro["id_libro"]}').get_json()
    assert [(f['sede'], f['total'], f['disponibles']) for f in filas] == [('Centro', 2, 2)]


def test_documentacion_swagger(cliente):
    assert cliente.get('/api/docs/').status_code == 200
    assert cliente.get('/api/openapi.yaml').status_code in (200, 404)
