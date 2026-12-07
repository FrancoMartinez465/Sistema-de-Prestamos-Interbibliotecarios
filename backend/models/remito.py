"""Remito: contexto del patrón State (como `Semaforo` en semana-09 §16.2).

El remito mantiene una referencia al estado actual y le delega cada
operación; es el estado quien decide la transición e invoca
cambiar_estado(). El cliente (RemitoService) solo pide la operación.
"""
import reloj
from patrones.estados_remito import Generado, estado_desde_nombre


class Remito:
    def __init__(self, estado_inicial=None, datos=None, restaurar=False):
        datos = datos or {}
        self.id_remito = datos.get('id_remito')
        self.fecha_emision = datos.get('fecha_emision')
        self.fecha_despacho = datos.get('fecha_despacho')
        self.fecha_recepcion = datos.get('fecha_recepcion')
        # Transiciones ocurridas en esta operación, para el historial.
        self.transiciones = []
        self._estado = None
        if restaurar:
            # Se recupera un estado guardado: no es una transición nueva,
            # por eso no se ejecuta entrar().
            self._estado = estado_inicial
        else:
            self.cambiar_estado(estado_inicial or Generado())

    @classmethod
    def desde_registro(cls, fila):
        return cls(estado_desde_nombre(fila['estado_actual']), datos=fila, restaurar=True)

    # ------------------------------------------------------------ patrón State
    def cambiar_estado(self, estado):
        anterior = None
        if self._estado is not None:
            self._estado.salir(self)
            anterior = self._estado.nombre
        self._estado = estado
        self._estado.entrar(self)
        self.transiciones.append({
            'estado_anterior': anterior,
            'estado_nuevo': estado.nombre,
            'fecha_hora': reloj.texto_fecha_hora(),
        })

    def siguiente(self):
        self._estado.siguiente(self)

    def actual(self):
        return type(self._estado).__name__

    @property
    def estado_actual(self):
        return self._estado.nombre

    @property
    def es_final(self):
        return self._estado.es_final

    # ------------------------------------------- operaciones delegadas al estado
    def empaquetar(self):
        self._estado.empaquetar(self)

    def despachar(self):
        self._estado.despachar(self)

    def arribar(self):
        self._estado.arribar(self)

    def recibir(self, con_incidencias=False):
        self._estado.recibir(self, con_incidencias)

    def anular(self):
        self._estado.anular(self)

    def extraviar(self):
        self._estado.extraviar(self)
