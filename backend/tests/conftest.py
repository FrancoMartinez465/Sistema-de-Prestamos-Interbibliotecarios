"""Fixtures compartidas por la suite de pruebas (pytest, DAO_parte_2 §10).

Cada prueba recibe una base SQLite en un archivo temporal nuevo. No se usa
':memory:' porque los DAO abren una conexión por operación (§13.10) y
cada conexión a ':memory:' vería una base vacía.
"""
from datetime import datetime

import pytest

import reloj
from app import create_app
from contenedor import Contenedor
from database.inicializar import crear_esquema

PASSWORD = 'clave-de-prueba'
MOMENTO_INICIAL = datetime(2026, 9, 1, 9, 0, 0)


@pytest.fixture(autouse=True)
def reloj_fijo():
    reloj.fijar(MOMENTO_INICIAL)
    yield
    reloj.liberar()


@pytest.fixture(autouse=True)
def hash_rapido(monkeypatch):
    """scrypt (el método por defecto) es lento a propósito; en las pruebas se
    usa un hash rápido. check_password_hash lee el método del propio hash."""
    from werkzeug.security import generate_password_hash
    monkeypatch.setattr('services.auth.generate_password_hash',
                        lambda password: generate_password_hash(password, method='pbkdf2:sha256:1'))


@pytest.fixture
def db_path(tmp_path):
    ruta = str(tmp_path / 'prueba.db')
    crear_esquema(ruta)
    return ruta


@pytest.fixture
def servicios(db_path):
    return Contenedor(db_path)


class Escenario:
    """Datos base: sedes Centro y Norte, un empleado por rol y sede, un libro
    con dos ejemplares en Centro y dos socios dados de alta en Norte."""

    def __init__(self, servicios):
        self.s = servicios
        self.centro = self.sede('Centro')
        self.norte = self.sede('Norte')
        self.admin = self.empleado('ADMIN', self.centro, 'admin')
        self.bib_centro = self.empleado('BIBLIOTECARIO', self.centro, 'bib_centro')
        self.bib_norte = self.empleado('BIBLIOTECARIO', self.norte, 'bib_norte')
        self.log_centro = self.empleado('LOGISTICA', self.centro, 'log_centro')
        self.log_norte = self.empleado('LOGISTICA', self.norte, 'log_norte')

        editorial = servicios.catalogo.crear_editorial({'nombre': 'Sudamericana'})
        categoria = servicios.catalogo.crear_categoria({'nombre': 'Novela'})
        autor = servicios.catalogo.crear_autor({'nombre': 'Julio', 'apellido': 'Cortázar'})
        self.libro = servicios.catalogo.crear_libro({
            'isbn': '9789500700001', 'titulo': 'Rayuela', 'id_editorial': editorial['id_editorial'],
            'id_categoria': categoria['id_categoria'], 'autores': [autor['id_autor']]})
        self.ejemplar = self.nuevo_ejemplar('CEN-001', self.centro)
        self.ejemplar2 = self.nuevo_ejemplar('CEN-002', self.centro)
        self.socio = self.nuevo_socio('30111222', 'ana@mail.com')
        self.socio2 = self.nuevo_socio('30333444', 'beto@mail.com')

    def sede(self, nombre):
        return self.s.sedes.crear({
            'nombre': nombre, 'calle': 'Calle', 'numero': '100', 'localidad': 'Córdoba',
            'provincia': 'Córdoba', 'telefono': '351000000', 'email': f'{nombre.lower()}@red.org'})

    def empleado(self, rol, sede, username):
        self.s.usuarios.crear({
            'legajo': username.upper(), 'nombre': username, 'apellido': 'Prueba', 'rol': rol,
            'id_sede': sede['id_sede'], 'username': username, 'password': PASSWORD})
        sesion, _version = self.s.auth.login({'username': username, 'password': PASSWORD})
        return sesion

    def nuevo_ejemplar(self, codigo, sede, libro=None):
        return self.s.ejemplares.crear(
            {'codigo_inventario': codigo, 'id_libro': (libro or self.libro)['id_libro'],
             'id_sede_propietaria': sede['id_sede']}, self.admin)

    def nuevo_socio(self, documento, email):
        return self.s.socios.crear({
            'tipo_documento': 'DNI', 'nro_documento': documento, 'nombre': 'Socio', 'apellido': documento,
            'email': email, 'id_sede_alta': self.norte['id_sede']})

    # ---------------------------------------------------- atajos de flujo
    def prestamo_interbibliotecario(self, ejemplar=None, socio=None):
        """Norte pide un ejemplar de Centro."""
        return self.s.prestamos.registrar({'id_socio': (socio or self.socio)['id_socio'],
                                           'id_ejemplar': (ejemplar or self.ejemplar)['id_ejemplar']},
                                          self.bib_norte)

    def remito_envio(self, *prestamos):
        return self.s.remitos.crear({'id_sede_destino': self.norte['id_sede'],
                                     'prestamos': [p['id_prestamo'] for p in prestamos]}, self.log_centro)

    def llevar_a_destino(self, remito, recepciones=None, horas_viaje=24):
        r = self.s.remitos
        r.empaquetar(remito['id_remito'], {}, self.log_centro)
        r.despachar(remito['id_remito'], {}, self.log_centro)
        reloj.avanzar(hours=horas_viaje)
        r.arribar(remito['id_remito'], {}, self.log_norte)
        return r.recibir(remito['id_remito'], {'recepciones': recepciones or []}, self.log_norte)

    def prestamo_entregado(self):
        prestamo = self.prestamo_interbibliotecario()
        self.llevar_a_destino(self.remito_envio(prestamo))
        return self.s.prestamos.entregar(prestamo['id_prestamo'], self.bib_norte)


@pytest.fixture
def escenario(servicios):
    return Escenario(servicios)


@pytest.fixture
def cliente(db_path, escenario):
    """Cliente HTTP de Flask sobre la misma base del escenario."""
    app = create_app(db_path, procesar_vencimientos=False)
    return app.test_client()


@pytest.fixture
def login(cliente):
    def iniciar(username):
        respuesta = cliente.post('/api/auth/login', json={'username': username, 'password': PASSWORD})
        assert respuesta.status_code == 200
        return cliente
    return iniciar
