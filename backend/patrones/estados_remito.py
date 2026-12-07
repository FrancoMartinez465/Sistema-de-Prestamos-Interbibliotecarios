"""Patrón State: ciclo de vida del remito.

Estructura según semana-09, cap. 16.2 (ejemplo del semáforo):
- `Estado` es la interfaz común con entrar(), salir() y siguiente().
- `EstadoRemito` es la clase base de los estados del remito, como
  `EstadoSemaforo` en el material.
- El contexto (`models.remito.Remito`) mantiene el estado actual y delega
  en él; cada estado concreto decide la transición e invoca
  contexto.cambiar_estado(...). La selección es interna (cap. 16.5.1).

Extensión acordada (propuesta técnica, no está en el material): el remito
tiene ramas (anular, extravío, recepción con incidencias), y siguiente()
solo cubre el camino principal. Por eso EstadoRemito agrega un método por
evento; por defecto rechazan la operación y cada estado concreto
implementa solo las transiciones que admite.

    GENERADO -> EMPAQUETADO -> DESPACHADO -> ARRIBADO -> RECIBIDO_CONFORME
        |            |              |            └──────> RECIBIDO_CON_INCIDENCIAS
        └──anular────┴──> ANULADO   └──extraviar──> EXTRAVIADO
"""
from abc import ABC, abstractmethod

import reloj
from excepciones import TransicionInvalida


class Estado(ABC):
    @abstractmethod
    def entrar(self, contexto):
        pass

    @abstractmethod
    def salir(self, contexto):
        pass

    @abstractmethod
    def siguiente(self, contexto):
        pass


class EstadoRemito(Estado):
    """Base de los estados del remito. Expone el nombre que se guarda en la
    base y si el estado es final (sin transiciones de salida)."""

    nombre = ''
    es_final = False

    def _rechazar(self, operacion):
        raise TransicionInvalida(
            'TRANSICION_INVALIDA', f'No se puede {operacion} un remito en estado {self.nombre}')

    def empaquetar(self, contexto):
        self._rechazar('empaquetar')

    def despachar(self, contexto):
        self._rechazar('despachar')

    def arribar(self, contexto):
        self._rechazar('registrar el arribo de')

    def recibir(self, contexto, con_incidencias):
        self._rechazar('recibir')

    def anular(self, contexto):
        self._rechazar('anular')

    def extraviar(self, contexto):
        self._rechazar('declarar extraviado')


class Generado(EstadoRemito):
    nombre = 'GENERADO'

    def entrar(self, contexto):
        contexto.fecha_emision = reloj.texto_fecha_hora()

    def salir(self, contexto):
        pass

    def siguiente(self, contexto):
        contexto.cambiar_estado(Empaquetado())

    def empaquetar(self, contexto):
        self.siguiente(contexto)

    def anular(self, contexto):
        contexto.cambiar_estado(Anulado())


class Empaquetado(EstadoRemito):
    nombre = 'EMPAQUETADO'

    def entrar(self, contexto):
        pass

    def salir(self, contexto):
        pass

    def siguiente(self, contexto):
        contexto.cambiar_estado(Despachado())

    def despachar(self, contexto):
        self.siguiente(contexto)

    def anular(self, contexto):
        contexto.cambiar_estado(Anulado())


class Despachado(EstadoRemito):
    nombre = 'DESPACHADO'

    def entrar(self, contexto):
        contexto.fecha_despacho = reloj.texto_fecha_hora()

    def salir(self, contexto):
        pass

    def siguiente(self, contexto):
        contexto.cambiar_estado(Arribado())

    def arribar(self, contexto):
        self.siguiente(contexto)

    def extraviar(self, contexto):
        contexto.cambiar_estado(Extraviado())


class Arribado(EstadoRemito):
    nombre = 'ARRIBADO'

    def entrar(self, contexto):
        pass

    def salir(self, contexto):
        pass

    def siguiente(self, contexto):
        contexto.cambiar_estado(RecibidoConforme())

    def recibir(self, contexto, con_incidencias):
        if con_incidencias:
            contexto.cambiar_estado(RecibidoConIncidencias())
        else:
            self.siguiente(contexto)


class EstadoFinal(EstadoRemito):
    """Estados sin transiciones de salida: siguiente() se rechaza."""

    es_final = True

    def entrar(self, contexto):
        pass

    def salir(self, contexto):
        pass

    def siguiente(self, contexto):
        self._rechazar('avanzar')


class RecibidoConforme(EstadoFinal):
    nombre = 'RECIBIDO_CONFORME'

    def entrar(self, contexto):
        contexto.fecha_recepcion = reloj.texto_fecha_hora()


class RecibidoConIncidencias(EstadoFinal):
    nombre = 'RECIBIDO_CON_INCIDENCIAS'

    def entrar(self, contexto):
        contexto.fecha_recepcion = reloj.texto_fecha_hora()


class Extraviado(EstadoFinal):
    nombre = 'EXTRAVIADO'


class Anulado(EstadoFinal):
    nombre = 'ANULADO'


# Reconstrucción del estado a partir del texto guardado en la base.
# Decisión 25: un diccionario simple, sin patrón Factory.
ESTADOS = {clase.nombre: clase for clase in (
    Generado, Empaquetado, Despachado, Arribado,
    RecibidoConforme, RecibidoConIncidencias, Extraviado, Anulado)}


def estado_desde_nombre(nombre):
    try:
        return ESTADOS[nombre]()
    except KeyError:
        raise ValueError(f'Estado de remito desconocido: {nombre}') from None
