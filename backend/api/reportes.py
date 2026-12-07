from flask import Blueprint, jsonify

from api.seguridad import ADMIN, BIBLIOTECARIO, LOGISTICA, filtros, requiere_roles, servicios

bp = Blueprint('reportes', __name__, url_prefix='/api')


@bp.get('/reportes/prestamos-activos')
@requiere_roles(ADMIN, BIBLIOTECARIO)
def prestamos_activos():
    return jsonify(servicios().reportes.prestamos_activos(filtros()))


@bp.get('/reportes/vencidos-multas')
@requiere_roles(ADMIN, BIBLIOTECARIO)
def vencidos_multas():
    return jsonify(servicios().reportes.vencidos_y_multas(filtros()))


@bp.get('/reportes/envios-incidencias')
@requiere_roles(ADMIN, LOGISTICA)
def envios_incidencias():
    return jsonify(servicios().reportes.envios_e_incidencias(filtros()))


@bp.get('/reportes/movimiento-sedes')
@requiere_roles(ADMIN, LOGISTICA)
def movimiento_sedes():
    return jsonify(servicios().reportes.movimiento_entre_sedes(filtros()))


@bp.post('/vencimientos/procesar')
@requiere_roles(ADMIN, BIBLIOTECARIO)
def procesar_vencimientos():
    return jsonify(servicios().vencimientos.procesar())
