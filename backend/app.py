"""Punto de entrada del backend.

Uso (desde la carpeta backend):
    python app.py            levanta la API en http://127.0.0.1:5000
Si existe frontend/dist (npm run build), también sirve la interfaz React.
"""
import os
from datetime import timedelta

from flask import Flask, abort, request, send_from_directory

import config
from api import registrar_api
from contenedor import Contenedor
from database.inicializar import crear_esquema


def create_app(db_path=None, procesar_vencimientos=True):
    app = Flask(__name__, static_folder=None)
    app.config.update(
        SECRET_KEY=config.SECRET_KEY,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        PERMANENT_SESSION_LIFETIME=timedelta(hours=10),
        MAX_CONTENT_LENGTH=config.MAX_CONTENT_LENGTH,  # QA-11
    )
    app.json.ensure_ascii = False
    app.json.sort_keys = False
    registrar_cabeceras_seguridad(app)

    db_path = db_path or config.DB_PATH
    crear_esquema(db_path)
    contenedor = Contenedor(db_path)
    app.extensions['contenedor'] = contenedor
    registrar_api(app)
    registrar_frontend(app)

    if procesar_vencimientos:
        resumen = contenedor.vencimientos.procesar()
        app.logger.info('Vencimientos procesados al iniciar: %s', resumen)
    return app


CSP_APLICACION = ("default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
                  "connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")
# Swagger UI arma su página con scripts y estilos embebidos.
CSP_DOCUMENTACION = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
                     "script-src 'self' 'unsafe-inline'; frame-ancestors 'none'")


def registrar_cabeceras_seguridad(app):
    """QA-17: cabeceras que evitan el clickjacking y la interpretación de
    tipos por el navegador, y limitan de dónde se cargan los recursos."""
    @app.after_request
    def cabeceras(respuesta):
        es_documentacion = request.path.startswith('/api/docs')
        respuesta.headers.setdefault('X-Content-Type-Options', 'nosniff')
        respuesta.headers.setdefault('X-Frame-Options', 'DENY')
        respuesta.headers.setdefault('Referrer-Policy', 'same-origin')
        respuesta.headers.setdefault('Content-Security-Policy',
                                     CSP_DOCUMENTACION if es_documentacion else CSP_APLICACION)
        return respuesta


def registrar_frontend(app):
    """Sirve la aplicación React compilada; las rutas desconocidas que no
    son de la API devuelven index.html (navegación del lado del cliente)."""
    dist = config.FRONTEND_DIST

    @app.get('/', defaults={'ruta': ''})
    @app.get('/<path:ruta>')
    def frontend(ruta):
        if ruta.startswith('api/'):
            abort(404)  # ruta de API inexistente: responde el manejador JSON
        if not (dist / 'index.html').exists():
            return ('Frontend no compilado. Ejecute "npm run build" en la carpeta frontend, '
                    'o use "npm run dev" y abra http://localhost:5173. '
                    'La documentación de la API está en /api/docs.'), 200
        if ruta and (dist / ruta).is_file():
            return send_from_directory(dist, ruta)
        return send_from_directory(dist, 'index.html')


if __name__ == '__main__':
    aplicacion = create_app()
    aplicacion.run(host='127.0.0.1', port=int(os.environ.get('PORT', 5000)),
                   debug=os.environ.get('FLASK_DEBUG') == '1', use_reloader=False)
