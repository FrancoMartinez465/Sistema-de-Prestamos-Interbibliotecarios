from flask import Blueprint, jsonify

from api.seguridad import BIBLIOTECARIO, filtros, requiere_roles, servicios

bp = Blueprint('multas', __name__, url_prefix='/api/multas')


@bp.get('')
@requiere_roles()
def listar():
    return jsonify(servicios().multas.listar(filtros()))


@bp.post('/<int:id_multa>/pagar')
@requiere_roles(BIBLIOTECARIO)
def pagar(id_multa):
    return jsonify(servicios().multas.pagar(id_multa))
