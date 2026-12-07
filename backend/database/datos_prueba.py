"""Datos de ejemplo para la demostración del sistema.

Se cargan a través de los servicios (no con INSERT directos), así respetan
las mismas reglas de negocio que el uso real. El reloj se fija en el
pasado para simular unas semanas de actividad y que los reportes tengan
contenido.

Usuarios de prueba (todos con la contraseña PASSWORD_PRUEBA):
    admin                          administrador (Sede Centro)
    bib_centro, bib_norte, bib_sur bibliotecarios
    log_centro, log_norte, log_sur encargados de logística
"""
from datetime import datetime, time, timedelta

import reloj
from contenedor import Contenedor

PASSWORD_PRUEBA = 'biblioteca123'

SEDES = [
    ('Centro', 'Av. Colón', '350', 'Córdoba', '5000', '0351-4220000', 'centro@bibliotecas-red.org'),
    ('Norte', 'Av. Rafael Núñez', '4500', 'Córdoba', '5009', '0351-4810000', 'norte@bibliotecas-red.org'),
    ('Sur', 'Av. Vélez Sarsfield', '1800', 'Córdoba', '5016', '0351-4650000', 'sur@bibliotecas-red.org'),
]

EMPLEADOS = [
    ('admin', 'Laura', 'Méndez', 'ADMIN', 'Centro'),
    ('bib_centro', 'Martín', 'Ríos', 'BIBLIOTECARIO', 'Centro'),
    ('bib_norte', 'Iván', 'Ledesma', 'BIBLIOTECARIO', 'Norte'),
    ('bib_sur', 'Analía', 'Ferreyra', 'BIBLIOTECARIO', 'Sur'),
    ('log_centro', 'Pablo', 'Sosa', 'LOGISTICA', 'Centro'),
    ('log_norte', 'Carla', 'Ojeda', 'LOGISTICA', 'Norte'),
    ('log_sur', 'Diego', 'Vera', 'LOGISTICA', 'Sur'),
]

AUTORES = [
    ('Julio', 'Cortázar', 'Argentina'), ('Jorge Luis', 'Borges', 'Argentina'),
    ('Gabriel', 'García Márquez', 'Colombia'), ('Isabel', 'Allende', 'Chile'),
    ('Ernesto', 'Sabato', 'Argentina'), ('Mario', 'Vargas Llosa', 'Perú'),
    ('Adolfo', 'Bioy Casares', 'Argentina'), ('Silvina', 'Ocampo', 'Argentina'),
    ('Yuval Noah', 'Harari', 'Israel'), ('Stephen', 'Hawking', 'Reino Unido'),
    ('Claudia', 'Piñeiro', 'Argentina'), ('Mariana', 'Enriquez', 'Argentina'),
]

# (isbn, título, editorial, categoría, autores, año, páginas)
LIBROS = [
    ('9789500700002', 'Rayuela', 'Sudamericana', 'Novela', ['Cortázar'], 1963, 600),
    ('9789875666474', 'Ficciones', 'Emecé', 'Cuento', ['Borges'], 1944, 224),
    ('9789500720505', 'Cien años de soledad', 'Sudamericana', 'Novela', ['García Márquez'], 1967, 496),
    ('9789875669871', 'La casa de los espíritus', 'Sudamericana', 'Novela', ['Allende'], 1982, 448),
    ('9789504904512', 'El túnel', 'Seix Barral', 'Novela', ['Sabato'], 1948, 160),
    ('9788420471839', 'La ciudad y los perros', 'Alfaguara', 'Novela', ['Vargas Llosa'], 1963, 512),
    ('9789500433382', 'La invención de Morel', 'Emecé', 'Novela', ['Bioy Casares'], 1940, 128),
    ('9789875662995', 'Antología de la literatura fantástica', 'Sudamericana', 'Cuento',
     ['Borges', 'Ocampo', 'Bioy Casares'], 1940, 480),
    ('9789875669482', 'Sapiens: de animales a dioses', 'Debate', 'Ensayo', ['Harari'], 2014, 496),
    ('9789875664050', 'Breve historia del tiempo', 'Crítica', 'Ciencia', ['Hawking'], 1988, 256),
    ('9789875666085', 'Las viudas de los jueves', 'Alfaguara', 'Novela', ['Piñeiro'], 2005, 320),
    ('9789504966169', 'Nuestra parte de noche', 'Anagrama', 'Novela', ['Enriquez'], 2019, 672),
]

# Ejemplares por sede para cada libro (en el orden de LIBROS): (Centro, Norte, Sur)
COPIAS = [(2, 1, 1), (2, 1, 0), (2, 1, 1), (1, 1, 0), (1, 0, 1), (1, 1, 0),
          (1, 0, 0), (1, 0, 0), (2, 1, 1), (1, 0, 1), (1, 1, 1), (1, 0, 1)]

SOCIOS = [
    ('30111222', 'Ana', 'Paz', 'Norte'), ('31222333', 'Bruno', 'Castro', 'Norte'),
    ('32333444', 'Carla', 'Gómez', 'Sur'), ('33444555', 'Diego', 'Luna', 'Centro'),
    ('34555666', 'Elena', 'Rojas', 'Centro'), ('35666777', 'Federico', 'Molina', 'Sur'),
    ('36777888', 'Gabriela', 'Torres', 'Norte'), ('37888999', 'Hernán', 'Acosta', 'Centro'),
    ('38999000', 'Inés', 'Herrera', 'Sur'), ('39000111', 'Joaquín', 'Medina', 'Norte'),
    ('40111222', 'Karina', 'Suárez', 'Centro'), ('41222333', 'Lucas', 'Ponce', 'Sur'),
    ('42333444', 'María', 'Benítez', 'Norte'), ('43444555', 'Nicolás', 'Quiroga', 'Centro'),
    ('44555666', 'Olga', 'Vidal', 'Sur'),
]

HORARIOS = [(dia, '08:00', '20:00') for dia in ('LUN', 'MAR', 'MIE', 'JUE', 'VIE')] + [('SAB', '09:00', '13:00')]


class Carga:
    def __init__(self, db_path):
        self.s = Contenedor(db_path)
        self.sedes = {}
        self.sesiones = {}
        self.libros = []
        self.ejemplares = {}  # (indice_libro, sede) -> [ejemplares]
        self.socios = []

    # ------------------------------------------------------------- estructura
    def estructura(self):
        for nombre, calle, numero, localidad, cp, telefono, email in SEDES:
            sede = self.s.sedes.crear({'nombre': nombre, 'calle': calle, 'numero': numero, 'localidad': localidad,
                                       'provincia': 'Córdoba', 'codigo_postal': cp, 'telefono': telefono,
                                       'email': email})
            for dia, apertura, cierre in HORARIOS:
                self.s.sedes.agregar_horario(sede['id_sede'], {'dia_semana': dia, 'hora_apertura': apertura,
                                                               'hora_cierre': cierre})
            self.sedes[nombre] = sede
        for indice, (username, nombre, apellido, rol, sede) in enumerate(EMPLEADOS, start=1):
            self.s.usuarios.crear({'legajo': f'L-{indice:03d}', 'nombre': nombre, 'apellido': apellido, 'rol': rol,
                                   'id_sede': self.sedes[sede]['id_sede'], 'username': username,
                                   'password': PASSWORD_PRUEBA})
            self.sesiones[username], _version = self.s.auth.login({'username': username,
                                                                    'password': PASSWORD_PRUEBA})

    def catalogo(self):
        c = self.s.catalogo
        editoriales = {n: c.crear_editorial({'nombre': n, 'pais': p})['id_editorial'] for n, p in (
            ('Sudamericana', 'Argentina'), ('Emecé', 'Argentina'), ('Seix Barral', 'España'),
            ('Alfaguara', 'España'), ('Debate', 'España'), ('Crítica', 'España'), ('Anagrama', 'España'))}
        categorias = {n: c.crear_categoria({'nombre': n})['id_categoria']
                      for n in ('Novela', 'Cuento', 'Ensayo', 'Ciencia')}
        autores = {apellido: c.crear_autor({'nombre': n, 'apellido': apellido, 'nacionalidad': nac})['id_autor']
                   for n, apellido, nac in AUTORES}
        for isbn, titulo, editorial, categoria, nombres, anio, paginas in LIBROS:
            self.libros.append(c.crear_libro({
                'isbn': isbn, 'titulo': titulo, 'id_editorial': editoriales[editorial],
                'id_categoria': categorias[categoria], 'autores': [autores[a] for a in nombres],
                'anio_edicion': anio, 'cantidad_paginas': paginas, 'idioma': 'Español'}))
        prefijos = {'Centro': 'CEN', 'Norte': 'NOR', 'Sur': 'SUR'}
        for indice, (libro, copias) in enumerate(zip(self.libros, COPIAS)):
            for sede, cantidad in zip(('Centro', 'Norte', 'Sur'), copias):
                for numero in range(1, cantidad + 1):
                    ejemplar = self.s.ejemplares.crear({
                        'codigo_inventario': f'{prefijos[sede]}-{indice + 1:03d}-{numero}',
                        'id_libro': libro['id_libro'], 'id_sede_propietaria': self.sedes[sede]['id_sede'],
                    }, self.sesiones['admin'])
                    self.ejemplares.setdefault((indice, sede), []).append(ejemplar)

    def socios_alta(self):
        for documento, nombre, apellido, sede in SOCIOS:
            self.socios.append(self.s.socios.crear({
                'tipo_documento': 'DNI', 'nro_documento': documento, 'nombre': nombre, 'apellido': apellido,
                'email': f'{nombre.lower()}.{apellido.lower()}@correo.com'.replace('í', 'i').replace('á', 'a')
                .replace('é', 'e').replace('ó', 'o').replace('ú', 'u'),
                'telefono': '351' + documento[-7:], 'id_sede_alta': self.sedes[sede]['id_sede']}))

    # ------------------------------------------------------------ actividad
    def ejemplar(self, libro, sede, numero=0):
        return self.ejemplares[(libro, sede)][numero]

    def prestar(self, socio, libro, sede_ejemplar, sede_destino, numero=0, entregar_ahora=False):
        bibliotecario = self.sesiones[f'bib_{sede_destino.lower()}']
        return self.s.prestamos.registrar({'id_socio': self.socios[socio]['id_socio'],
                                           'id_ejemplar': self.ejemplar(libro, sede_ejemplar, numero)['id_ejemplar'],
                                           'entregar_ahora': entregar_ahora}, bibliotecario)

    def enviar(self, prestamos, origen, destino, horas, incidencias=None, entregar=True):
        """incidencias: {id_prestamo: (estado_recepcion, observaciones)} para la revisión de recepción."""
        r = self.s.remitos
        log_origen, log_destino = self.sesiones[f'log_{origen.lower()}'], self.sesiones[f'log_{destino.lower()}']
        remito = r.crear({'id_sede_destino': self.sedes[destino]['id_sede'],
                          'prestamos': [p['id_prestamo'] for p in prestamos], 'transportista': 'Correo interno'},
                         log_origen)
        recepciones = [{'id_detalle': d['id_detalle'], 'estado_recepcion': incidencias[d['id_prestamo']][0],
                        'observaciones': incidencias[d['id_prestamo']][1]}
                       for d in remito['detalles'] if d['id_prestamo'] in (incidencias or {})]
        r.empaquetar(remito['id_remito'], {}, log_origen)
        reloj.avanzar(hours=1)
        r.despachar(remito['id_remito'], {}, log_origen)
        reloj.avanzar(hours=horas)
        r.arribar(remito['id_remito'], {}, log_destino)
        reloj.avanzar(minutes=30)
        remito = r.recibir(remito['id_remito'], {'recepciones': recepciones}, log_destino)
        if entregar:
            for prestamo in prestamos:
                if self.s.prestamos.obtener(prestamo['id_prestamo'])['estado'] == 'LISTO_PARA_RETIRO':
                    self.s.prestamos.entregar(prestamo['id_prestamo'], self.sesiones[f'bib_{destino.lower()}'])
        return remito

    def devolver(self, prestamo, sede, estado='BUENO'):
        return self.s.devoluciones.registrar(prestamo['id_prestamo'], {'estado_fisico_devuelto': estado},
                                             self.sesiones[f'bib_{sede.lower()}'])

    def retornar(self, ejemplares, origen, destino, horas):
        r = self.s.remitos
        log_origen, log_destino = self.sesiones[f'log_{origen.lower()}'], self.sesiones[f'log_{destino.lower()}']
        remito = r.crear({'tipo': 'RETORNO', 'id_sede_destino': self.sedes[destino]['id_sede'],
                          'ejemplares': [e['id_ejemplar'] for e in ejemplares]}, log_origen)
        r.empaquetar(remito['id_remito'], {}, log_origen)
        r.despachar(remito['id_remito'], {}, log_origen)
        reloj.avanzar(hours=horas)
        r.arribar(remito['id_remito'], {}, log_destino)
        return r.recibir(remito['id_remito'], {}, log_destino)

    def dia(self, dias):
        """Avanza al día siguiente indicado, a las 9 de la mañana."""
        siguiente = (reloj.ahora() + timedelta(days=dias)).date()
        reloj.fijar(datetime.combine(siguiente, time(9, 0)))

    def actividad(self):
        # Semana 1: préstamos interbibliotecarios Centro -> Norte y Centro -> Sur.
        p1 = self.prestar(0, 0, 'Centro', 'Norte')                 # Ana pide Rayuela
        p2 = self.prestar(1, 2, 'Centro', 'Norte')                 # Bruno: Cien años de soledad
        self.enviar([p1, p2], 'Centro', 'Norte', horas=20)
        p3 = self.prestar(2, 3, 'Centro', 'Sur')                   # Carla: La casa de los espíritus
        self.enviar([p3], 'Centro', 'Sur', horas=30)
        p4 = self.prestar(3, 8, 'Centro', 'Centro', entregar_ahora=True)  # Diego, local
        self.dia(2)
        p5 = self.prestar(5, 1, 'Centro', 'Sur')                   # Federico: Ficciones
        p6 = self.prestar(8, 6, 'Centro', 'Sur')                   # Inés: La invención de Morel
        remito = self.s.remitos.crear({'id_sede_destino': self.sedes['Sur']['id_sede'],
                                       'prestamos': [p5['id_prestamo'], p6['id_prestamo']]}, self.sesiones['log_centro'])
        self.s.remitos.anular(remito['id_remito'], {'observacion': 'Se rearma el envío'}, self.sesiones['log_centro'])
        self.enviar([p5, p6], 'Centro', 'Sur', horas=26,
                    incidencias={p6['id_prestamo']: ('DANIADO', 'Lomo despegado')})

        # Semana 2: Norte -> Centro, un envío que se pierde y devoluciones.
        self.dia(4)
        p7 = self.prestar(4, 4, 'Sur', 'Centro')                   # Elena: El túnel (de Sur)
        self.enviar([p7], 'Sur', 'Centro', horas=28)
        p8 = self.prestar(6, 5, 'Norte', 'Centro')                 # Gabriela: La ciudad y los perros (de Norte)
        self.enviar([p8], 'Norte', 'Centro', horas=18)
        p9 = self.prestar(9, 9, 'Sur', 'Norte')                    # Joaquín: Breve historia del tiempo (de Sur)
        r = self.s.remitos
        perdido = r.crear({'id_sede_destino': self.sedes['Norte']['id_sede'], 'prestamos': [p9['id_prestamo']]},
                          self.sesiones['log_sur'])
        r.empaquetar(perdido['id_remito'], {}, self.sesiones['log_sur'])
        r.despachar(perdido['id_remito'], {}, self.sesiones['log_sur'])
        self.dia(3)
        r.extraviar(perdido['id_remito'], {'observacion': 'El transporte no registró la entrega'},
                    self.sesiones['log_sur'])
        self.devolver(p1, 'Norte')
        self.devolver(p4, 'Centro')

        # Semana 3: más movimiento y un retorno a Centro.
        self.dia(4)
        p10 = self.prestar(10, 10, 'Norte', 'Centro')              # Karina: Las viudas de los jueves (de Norte)
        self.enviar([p10], 'Norte', 'Centro', horas=16)
        p11 = self.prestar(11, 11, 'Centro', 'Sur')                # Lucas: Nuestra parte de noche
        self.enviar([p11], 'Centro', 'Sur', horas=32)
        self.devolver(p2, 'Norte', 'REGULAR')
        self.retornar([self.ejemplar(0, 'Centro'), self.ejemplar(2, 'Centro')], 'Norte', 'Centro', horas=22)
        p12 = self.prestar(7, 7, 'Centro', 'Centro', entregar_ahora=True)  # Hernán, local

        # Semana 4: devoluciones tardías (generan multas e inhabilitaciones).
        self.dia(6)
        self.devolver(p3, 'Sur', 'DANIADO')                        # vuelve tarde y dañado
        self.devolver(p5, 'Sur')                                   # vuelve tarde
        self.devolver(p12, 'Centro')
        p13 = self.prestar(12, 0, 'Centro', 'Norte')               # María: Rayuela otra vez
        self.enviar([p13], 'Centro', 'Norte', horas=21)

    def recientes(self):
        """Últimos dos días: préstamos en curso y reservas en cola vigentes hoy."""
        self.prestar(13, 8, 'Norte', 'Norte', entregar_ahora=True)  # Nicolás, local (Sapiens de Norte)
        p15 = self.prestar(14, 1, 'Norte', 'Sur')                  # Olga: Ficciones (de Norte)
        self.enviar([p15], 'Norte', 'Sur', horas=19, entregar=False)
        reserva_sesion = self.sesiones['bib_norte']
        for socio in (0, 6):  # Ana y Gabriela esperan "La invención de Morel" (único ejemplar en reparación)
            self.s.reservas.crear({'id_socio': self.socios[socio]['id_socio'],
                                   'id_libro': self.libros[6]['id_libro']}, reserva_sesion)
        self.s.reservas.crear({'id_socio': self.socios[9]['id_socio'], 'id_libro': self.libros[9]['id_libro'],
                               'id_sede_retiro': self.sedes['Norte']['id_sede']}, reserva_sesion)
        reloj.avanzar(hours=2)
        self.prestar(1, 11, 'Sur', 'Sur', entregar_ahora=True)      # Bruno, local en Sur
        # Un envío Sur -> Norte que hoy está viajando (material en tránsito).
        en_viaje = self.prestar(7, 0, 'Sur', 'Norte')                # Hernán: Rayuela (de Sur)
        log_sur = self.sesiones['log_sur']
        remito = self.s.remitos.crear({'id_sede_destino': self.sedes['Norte']['id_sede'],
                                       'prestamos': [en_viaje['id_prestamo']], 'transportista': 'Correo interno'},
                                      log_sur)
        self.s.remitos.empaquetar(remito['id_remito'], {}, log_sur)
        self.s.remitos.despachar(remito['id_remito'], {}, log_sur)


def cargar(db_path):
    """Carga los datos de ejemplo simulando las últimas semanas de actividad."""
    hoy = reloj.hoy()
    carga = Carga(db_path)
    try:
        reloj.fijar(datetime.combine(hoy - timedelta(days=45), time(9, 0)))
        carga.estructura()
        carga.catalogo()
        carga.socios_alta()
        carga.actividad()
        hace_dos_dias = datetime.combine(hoy - timedelta(days=2), time(9, 0))
        if reloj.ahora() > hace_dos_dias:
            raise RuntimeError('La actividad histórica de ejemplo superó la fecha actual')
        reloj.fijar(hace_dos_dias)
        carga.recientes()
    finally:
        reloj.liberar()
    carga.s.vencimientos.procesar()  # con la fecha real: marca vencidos y avisos
    return carga
