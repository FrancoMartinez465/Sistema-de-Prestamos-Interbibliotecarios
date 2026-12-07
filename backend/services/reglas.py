"""Reglas de negocio de la consigna compartidas por varios servicios.

Cada función recibe la conexión de la transacción en curso (`cx`) para
leer datos consistentes con lo que el servicio está por grabar.
"""
from excepciones import NoEncontrado, ReglaNegocio


def obtener_o_error(dao, id_registro, entidad, cx=None):
    registro = dao.obtener_por_id(id_registro, cx)
    if registro is None:
        raise NoEncontrado(f'{entidad.upper()}_NO_ENCONTRADO', f'No existe {entidad} con id {id_registro}')
    return registro


def exigir_sede_activa(sede_dao, id_sede, cx=None):
    """Validación: no iniciar préstamos, reservas ni envíos hacia o desde
    una sede dada de baja."""
    sede = obtener_o_error(sede_dao, id_sede, 'sede', cx)
    if sede['estado'] != 'ACTIVA':
        raise ReglaNegocio('SEDE_DADA_DE_BAJA', f'La sede {sede["nombre"]} está dada de baja')
    return sede


def exigir_socio_habilitado(socio_dao, inhabilitacion_dao, id_socio, fecha, cx=None):
    """Validación: no prestar material a socios inhabilitados.

    La fuente de verdad son las sanciones (con su período): un socio puede
    operar si no está dado de baja y no tiene una inhabilitación vigente a
    la fecha. El campo `estado` refleja esa situación y lo sincroniza el
    proceso de vencimientos cuando las sanciones terminan.
    """
    socio = obtener_o_error(socio_dao, id_socio, 'socio', cx)
    if socio['estado'] == 'BAJA':
        raise ReglaNegocio('SOCIO_INHABILITADO', f'El socio {socio["nro_socio"]} está dado de baja')
    vigente = inhabilitacion_dao.obtener_vigente(id_socio, fecha, cx)
    if vigente:
        hasta = f' hasta el {vigente["fecha_hasta"]}' if vigente['fecha_hasta'] else ''
        raise ReglaNegocio('SOCIO_INHABILITADO',
                           f'El socio {socio["nro_socio"]} tiene una inhabilitación vigente{hasta}')
    return socio


def exigir_ejemplar_disponible(ejemplar, id_reserva=None, reserva=None):
    """Validación: no prestar ejemplares no disponibles.

    Un ejemplar RESERVADO solo puede prestarse a la reserva que lo tiene asignado.
    """
    if ejemplar['estado_circulacion'] == 'DISPONIBLE':
        return
    if (ejemplar['estado_circulacion'] == 'RESERVADO' and reserva is not None
            and reserva['id_reserva'] == id_reserva
            and reserva['id_ejemplar_asignado'] == ejemplar['id_ejemplar']):
        return
    raise ReglaNegocio('EJEMPLAR_NO_DISPONIBLE',
                       f'El ejemplar {ejemplar["codigo_inventario"]} no está disponible '
                       f'(estado: {ejemplar["estado_circulacion"]})')


def exigir_ejemplar_en_sede_origen(ejemplar, id_sede_origen):
    """Validación: no prestar ejemplares que no pertenezcan a la sede de
    origen del préstamo (y que estén físicamente en ella)."""
    if ejemplar['id_sede_propietaria'] != id_sede_origen:
        raise ReglaNegocio('EJEMPLAR_NO_PERTENECE_A_SEDE',
                           f'El ejemplar {ejemplar["codigo_inventario"]} pertenece a la sede '
                           f'{ejemplar["sede_propietaria"]}, no a la sede de origen indicada')
    if ejemplar['id_sede_actual'] != ejemplar['id_sede_propietaria']:
        raise ReglaNegocio('EJEMPLAR_FUERA_DE_SEDE',
                           f'El ejemplar {ejemplar["codigo_inventario"]} no está en su sede '
                           f'(se encuentra en {ejemplar["sede_actual"]})')
