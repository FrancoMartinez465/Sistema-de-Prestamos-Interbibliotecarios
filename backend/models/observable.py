"""Sujeto observable del dominio.

Hereda del Subject del material (observer.py) sin modificarlo. Como
update() no recibe parámetros, el sujeto deja el dato del evento en el
atributo `evento` antes de llamar a notify(), y cada observador lo lee
desde su sujeto (decisión 29, opción A).
"""
from observer import Subject


class EntidadObservable(Subject):
    def __init__(self, datos):
        super().__init__()
        self.datos = datos
        self.evento = None

    def registrar_evento(self, tipo, mensaje):
        """Carga el evento que verán los observadores en el próximo notify()."""
        self.evento = {
            'tipo': tipo,
            'mensaje': mensaje,
            'id_socio': self.datos['id_socio'],
            'id_prestamo': None,
            'id_reserva': None,
        }
        return self.evento
