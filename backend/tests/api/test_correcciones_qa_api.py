"""Hallazgos del reporte de QA que se verifican por HTTP."""
PASSWORD = 'clave-de-prueba'  # la del escenario de conftest.py


def error(respuesta):
    return respuesta.get_json()['error']['codigo']


def otro_cliente(cliente):
    """Un segundo navegador sobre la misma aplicación."""
    return cliente.application.test_client()


# QA-05 ------------------------------------------------------------------------
def test_qa05_la_cookie_copiada_no_sirve_despues_del_logout(login):
    cliente = login('bib_norte')
    cookie = cliente.get_cookie('session').value
    assert cliente.post('/api/auth/logout').status_code == 204

    atacante = otro_cliente(cliente)
    atacante.set_cookie('session', cookie)
    respuesta = atacante.get('/api/socios')
    assert respuesta.status_code == 401
    assert error(respuesta) == 'SESION_REQUERIDA'


def test_qa05_cambiar_la_contrasena_cierra_las_otras_sesiones(login):
    cliente = login('bib_norte')
    copia = otro_cliente(cliente)
    copia.set_cookie('session', cliente.get_cookie('session').value)
    assert copia.get('/api/socios').status_code == 200

    respuesta = cliente.put('/api/auth/password', json={'password_actual': PASSWORD, 'password_nueva': 'otra-clave-1'})
    assert respuesta.status_code == 204
    assert cliente.get('/api/socios').status_code == 200   # la sesión actual sigue
    assert copia.get('/api/socios').status_code == 401     # la copia anterior no


# QA-09 ------------------------------------------------------------------------
def test_qa09_booleano_en_texto_responde_400(login, escenario):
    respuesta = login('bib_centro').post('/api/prestamos', json={
        'id_socio': escenario.socio['id_socio'], 'id_ejemplar': escenario.ejemplar['id_ejemplar'],
        'entregar_ahora': 'false'})
    assert respuesta.status_code == 400 and error(respuesta) == 'TIPO_INVALIDO'


# QA-11 ------------------------------------------------------------------------
def test_qa11_un_cuerpo_demasiado_grande_responde_413(login):
    respuesta = login('admin').post('/api/editoriales', json={'nombre': 'X' * 2_000_000})
    assert respuesta.status_code == 413
    assert error(respuesta) == 'CUERPO_DEMASIADO_GRANDE'


def test_qa11_un_texto_demasiado_largo_responde_400(login):
    respuesta = login('admin').post('/api/editoriales', json={'nombre': 'X' * 300})
    assert respuesta.status_code == 400 and error(respuesta) == 'TEXTO_DEMASIADO_LARGO'


# QA-13 y QA-14 -----------------------------------------------------------------
def test_qa13_un_id_decimal_responde_400(login, escenario):
    respuesta = login('bib_norte').post('/api/prestamos', json={'id_socio': 3.99, 'id_ejemplar': 1})
    assert respuesta.status_code == 400 and error(respuesta) == 'TIPO_INVALIDO'


def test_qa14_un_id_enorme_responde_404(login):
    respuesta = login('bib_norte').get('/api/socios/99999999999999999999999')
    assert respuesta.status_code == 404


# QA-16 ------------------------------------------------------------------------
def test_qa16_login_con_mayusculas(cliente):
    respuesta = cliente.post('/api/auth/login', json={'username': 'BIB_NORTE', 'password': PASSWORD})
    assert respuesta.status_code == 200
    assert respuesta.get_json()['username'] == 'bib_norte'


# QA-17 ------------------------------------------------------------------------
def test_qa17_cabeceras_de_seguridad(cliente):
    respuesta = cliente.get('/api/sedes')
    assert respuesta.headers['X-Content-Type-Options'] == 'nosniff'
    assert respuesta.headers['X-Frame-Options'] == 'DENY'
    assert "frame-ancestors 'none'" in respuesta.headers['Content-Security-Policy']
    assert "'unsafe-inline'" not in respuesta.headers['Content-Security-Policy']
    docs = cliente.get('/api/docs/')
    assert docs.status_code == 200
    assert "'unsafe-inline'" in docs.headers['Content-Security-Policy']  # Swagger UI lo necesita
