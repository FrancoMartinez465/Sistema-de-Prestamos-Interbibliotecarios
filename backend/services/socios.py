"""Proceso 2: administrar socios (incluye inhabilitaciones e historial de lecturas)."""
import re

import reloj
from database.conexion import transaccion
from excepciones import DatosInvalidos, ReglaNegocio
from services import reglas
from services import validaciones as v

TIPOS_DOCUMENTO = ('DNI', 'PAS', 'LC', 'LE')
MOTIVOS_INHABILITACION = ('ATRASO', 'DANIO', 'EXTRAVIO', 'MULTA_IMPAGA', 'ADMINISTRATIVO')


def normalizar_documento(datos):
    """QA-10: solo letras y dígitos, en mayúsculas. "30.111.222" y "30111222"
    son el mismo documento (igual que el ISBN en el catálogo)."""
    documento = re.sub(r'[^0-9A-Za-z]', '', v.texto(datos, 'nro_documento', maximo=30)).upper()
    if not documento:
        raise DatosInvalidos('DOCUMENTO_INVALIDO', 'El número de documento debe tener letras o dígitos')
    return documento


class SocioService:
    def __init__(self, db_path, socio_dao, inhabilitacion_dao, sede_dao, prestamo_dao):
        self.db_path = db_path
        self.socio_dao = socio_dao
        self.inhabilitacion_dao = inhabilitacion_dao
        self.sede_dao = sede_dao
        self.prestamo_dao = prestamo_dao

    def listar(self, filtros):
        return self.socio_dao.listar(
            texto=v.texto(filtros, 'texto', obligatorio=False),
            estado=v.opcion(filtros, 'estado', ('HABILITADO', 'INHABILITADO', 'BAJA'), obligatorio=False),
            fecha=reloj.texto_fecha())

    def obtener(self, id_socio):
        socio = reglas.obtener_o_error(self.socio_dao, id_socio, 'socio')
        socio['inhabilitaciones'] = self.inhabilitacion_dao.listar(id_socio=id_socio)
        vigente = self.inhabilitacion_dao.obtener_vigente(id_socio, reloj.texto_fecha())
        socio['inhabilitacion_vigente'] = vigente
        socio['puede_operar'] = socio['estado'] != 'BAJA' and vigente is None
        return socio

    def _datos(self, datos, parcial=False):
        resultado = {}
        campos = {
            'tipo_documento': lambda: v.opcion(datos, 'tipo_documento', TIPOS_DOCUMENTO),
            'nro_documento': lambda: normalizar_documento(datos),
            'nombre': lambda: v.texto(datos, 'nombre', maximo=60),
            'apellido': lambda: v.texto(datos, 'apellido', maximo=60),
            'email': lambda: v.email(datos, 'email'),
            'telefono': lambda: v.texto(datos, 'telefono', obligatorio=False, maximo=30),
            'domicilio': lambda: v.texto(datos, 'domicilio', obligatorio=False, maximo=150),
            'fecha_nacimiento': lambda: v.fecha(datos, 'fecha_nacimiento', obligatorio=False,
                                                minima=v.FECHA_MINIMA, maxima=reloj.hoy()),  # QA-19
            'id_sede_alta': lambda: v.entero(datos, 'id_sede_alta'),
        }
        for campo, leer in campos.items():
            if not parcial or campo in datos:
                resultado[campo] = leer()
        return resultado

    def crear(self, datos):
        socio = self._datos(datos)
        with transaccion(self.db_path) as cx:
            reglas.exigir_sede_activa(self.sede_dao, socio['id_sede_alta'], cx)
            socio['nro_socio'] = self.socio_dao.siguiente_numero(cx)
            socio['fecha_alta'] = reloj.texto_fecha()
            id_socio = self.socio_dao.crear(socio, cx)
        return self.obtener(id_socio)

    def actualizar(self, id_socio, datos):
        cambios = self._datos(datos, parcial=True)
        reglas.obtener_o_error(self.socio_dao, id_socio, 'socio')
        self.socio_dao.actualizar(id_socio, cambios)
        return self.obtener(id_socio)

    # ------------------------------------------------------- inhabilitaciones
    def registrar_inhabilitacion(self, cx, id_socio, motivo, fecha_desde, fecha_hasta=None,
                                 id_prestamo=None, observaciones=None):
        """Registra la sanción y deja al socio INHABILITADO. Usa la transacción
        del servicio que la invoca (por ejemplo, una devolución con atraso)."""
        self.inhabilitacion_dao.crear({
            'id_socio': id_socio, 'id_prestamo': id_prestamo, 'motivo': motivo,
            'fecha_desde': fecha_desde, 'fecha_hasta': fecha_hasta, 'observaciones': observaciones,
        }, cx)
        self.socio_dao.actualizar(id_socio, {'estado': 'INHABILITADO'}, cx)

    def inhabilitar(self, id_socio, datos):
        motivo = v.opcion(datos, 'motivo', MOTIVOS_INHABILITACION, obligatorio=False, defecto='ADMINISTRATIVO')
        fecha_hasta = v.fecha(datos, 'fecha_hasta', obligatorio=False)
        hoy = reloj.texto_fecha()
        if fecha_hasta and fecha_hasta < hoy:
            raise ReglaNegocio('FECHA_INVALIDA', 'La fecha de fin no puede ser anterior a hoy')
        with transaccion(self.db_path) as cx:
            socio = reglas.obtener_o_error(self.socio_dao, id_socio, 'socio', cx)
            if socio['estado'] == 'BAJA':
                raise ReglaNegocio('SOCIO_DADO_DE_BAJA', 'El socio está dado de baja')
            self.registrar_inhabilitacion(cx, id_socio, motivo, hoy, fecha_hasta,
                                          observaciones=v.texto(datos, 'observaciones', obligatorio=False))
        return self.obtener(id_socio)

    def rehabilitar(self, id_socio):
        with transaccion(self.db_path) as cx:
            socio = reglas.obtener_o_error(self.socio_dao, id_socio, 'socio', cx)
            if socio['estado'] == 'BAJA':
                raise ReglaNegocio('SOCIO_DADO_DE_BAJA', 'El socio está dado de baja')
            self.inhabilitacion_dao.levantar_vigentes(id_socio, reloj.texto_fecha(), cx)
            self.socio_dao.actualizar(id_socio, {'estado': 'HABILITADO'}, cx)
        return self.obtener(id_socio)

    def historial_lecturas(self, id_socio):
        reglas.obtener_o_error(self.socio_dao, id_socio, 'socio')
        return self.prestamo_dao.historial_lecturas(id_socio)
