"""Capa api: rutas Flask. Traducen HTTP <-> servicios; no tienen SQL ni reglas de negocio."""
from api import (auth, catalogo, documentacion, ejemplares, multas, notificaciones, prestamos, remitos,
                 reportes, reservas, sedes, socios, usuarios)
from api.errores import registrar_manejadores

MODULOS = (auth, usuarios, sedes, socios, catalogo, ejemplares, prestamos, reservas, remitos, multas,
           notificaciones, reportes, documentacion)


def registrar_api(app):
    for modulo in MODULOS:
        app.register_blueprint(modulo.bp)
    app.register_blueprint(documentacion.swagger)
    registrar_manejadores(app)
