"""Observador concreto del patrón Observer (Patrones.pdf, págs. 15-16).

Como el ConcreteObserver y el Cliente del material, hereda de Observer e
implementa update() sin parámetros. Recibe a su sujeto en el constructor
y lo consulta al ser notificado (decisión 29, opción A).

El envío es simulado (decisión 23): la notificación se registra como
ENVIADA por EMAIL y queda visible en la interfaz.
"""
import reloj
from observer import Observer


class NotificacionObserver(Observer):
    def __init__(self, sujeto, notificacion_dao, canal='EMAIL'):
        super().__init__()
        self._sujeto = sujeto
        self._notificacion_dao = notificacion_dao
        self._canal = canal

    def update(self):
        evento = self._sujeto.evento
        if evento is None:
            return
        self._notificacion_dao.crear({
            'id_socio': evento['id_socio'],
            'id_prestamo': evento.get('id_prestamo'),
            'id_reserva': evento.get('id_reserva'),
            'tipo': evento['tipo'],
            'canal': self._canal,
            'mensaje': evento['mensaje'],
            'fecha_envio': reloj.texto_fecha_hora(),
            'estado': 'ENVIADA',
        })
