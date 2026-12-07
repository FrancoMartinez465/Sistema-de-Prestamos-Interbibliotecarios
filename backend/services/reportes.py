"""Reportes (la consigna exige al menos cuatro no triviales; decisión 34).

Las consultas están en los DAO de las tablas involucradas (DAO_parte_2
§13.10); este servicio arma totales, tasas y resúmenes.
"""
import reloj
from patrones.estrategias_multa import DatosDevolucion, MultaPorAtraso
from services import validaciones as v


def _tasa(parte, total):
    return round(100.0 * parte / total, 2) if total else None


class ReporteService:
    def __init__(self, prestamo_dao, multa_dao, remito_dao, detalle_remito_dao):
        self.prestamo_dao = prestamo_dao
        self.multa_dao = multa_dao
        self.remito_dao = remito_dao
        self.detalle_remito_dao = detalle_remito_dao

    # 1 ----------------------------------------------------------------------
    def prestamos_activos(self, filtros):
        id_sede = v.entero(filtros, 'id_sede', obligatorio=False)
        prestamos = self.prestamo_dao.reporte_abiertos(id_sede)
        en_transito = self.remito_dao.material_en_transito(id_sede)
        resumen = {}
        for prestamo in prestamos:
            resumen[prestamo['estado']] = resumen.get(prestamo['estado'], 0) + 1
        return {
            'generado': reloj.texto_fecha_hora(),
            'total_prestamos_abiertos': len(prestamos),
            'total_locales': sum(p['tipo'] == 'LOCAL' for p in prestamos),
            'total_interbibliotecarios': sum(p['tipo'] == 'INTERBIBLIOTECARIO' for p in prestamos),
            'resumen_por_estado': [{'estado': e, 'cantidad': c} for e, c in sorted(resumen.items())],
            'prestamos': prestamos,
            'total_ejemplares_en_transito': len(en_transito),
            'material_en_transito': en_transito,
        }

    # 2 ----------------------------------------------------------------------
    def vencidos_y_multas(self, filtros):
        id_sede = v.entero(filtros, 'id_sede', obligatorio=False)
        estrategia = MultaPorAtraso()
        vencidos = self.prestamo_dao.reporte_vencidos(reloj.texto_fecha(), id_sede)
        for prestamo in vencidos:
            # La estrategia calcula con Decimal (QA-24); el JSON lleva un número.
            prestamo['multa_estimada'] = float(estrategia.calcular(DatosDevolucion(prestamo['dias_atraso'], None)))
        multas = self.multa_dao.reporte_por_socio()
        return {
            'generado': reloj.texto_fecha_hora(),
            'total_vencidos': len(vencidos),
            'multa_estimada_total': round(sum(p['multa_estimada'] for p in vencidos), 2),
            'vencidos': vencidos,
            'multas_por_socio': multas,
            'multas_total': round(sum(m['total'] for m in multas), 2),
            'multas_pendiente': round(sum(m['pendiente'] for m in multas), 2),
            'multas_pagado': round(sum(m['pagado'] for m in multas), 2),
        }

    # 3 ----------------------------------------------------------------------
    def envios_e_incidencias(self, filtros):
        desde = v.fecha(filtros, 'desde', obligatorio=False)
        hasta = v.fecha(filtros, 'hasta', obligatorio=False)
        por_estado = {f['estado_actual']: f['cantidad'] for f in self.remito_dao.reporte_por_estado(desde, hasta)}
        exitosos = por_estado.get('RECIBIDO_CONFORME', 0)
        con_incidencias = por_estado.get('RECIBIDO_CON_INCIDENCIAS', 0)
        extraviados = por_estado.get('EXTRAVIADO', 0)
        finalizados = exitosos + con_incidencias + extraviados
        por_sede = self.remito_dao.reporte_por_sede_origen(desde, hasta)
        for fila in por_sede:
            fila['tasa_exito'] = _tasa(fila['exitosos'], fila['finalizados'])
        incidencias = {f['estado_recepcion']: f['cantidad']
                       for f in self.detalle_remito_dao.reporte_incidencias(desde, hasta)}
        revisados = sum(incidencias.values())
        return {
            'generado': reloj.texto_fecha_hora(),
            'periodo': {'desde': desde, 'hasta': hasta},
            'remitos_por_estado': [{'estado': e, 'cantidad': c} for e, c in sorted(por_estado.items())],
            'remitos_finalizados': finalizados,
            'remitos_exitosos': exitosos,
            'remitos_con_incidencias': con_incidencias,
            'remitos_extraviados': extraviados,
            'tasa_exito': _tasa(exitosos, finalizados),
            'por_sede_origen': por_sede,
            'ejemplares_revisados': revisados,
            'ejemplares_conformes': incidencias.get('CONFORME', 0),
            'tasa_ejemplares_conformes': _tasa(incidencias.get('CONFORME', 0), revisados),
            'incidencias_por_tipo': [{'tipo': t, 'cantidad': incidencias.get(t, 0)}
                                     for t in ('DANIADO', 'EXTRAVIADO', 'DESTRUIDO')],
        }

    # 4 ----------------------------------------------------------------------
    def movimiento_entre_sedes(self, filtros):
        desde = v.fecha(filtros, 'desde', obligatorio=False)
        hasta = v.fecha(filtros, 'hasta', obligatorio=False)
        rutas = self.remito_dao.reporte_movimiento(desde, hasta)
        por_sede = {}
        for ruta in rutas:
            for clave, nombre, campo in (('id_sede_origen', 'sede_origen', 'enviados'),
                                         ('id_sede_destino', 'sede_destino', 'recibidos')):
                sede = por_sede.setdefault(ruta[clave], {'id_sede': ruta[clave], 'sede': ruta[nombre],
                                                         'enviados': 0, 'recibidos': 0})
                sede[campo] += ruta['ejemplares']
        arribados = [r for r in rutas if r['horas_promedio_transito'] is not None]
        horas_totales = sum(r['horas_promedio_transito'] * r['remitos_arribados'] for r in arribados)
        cantidad = sum(r['remitos_arribados'] for r in arribados)
        return {
            'generado': reloj.texto_fecha_hora(),
            'periodo': {'desde': desde, 'hasta': hasta},
            'rutas': rutas,
            'por_sede': sorted(por_sede.values(), key=lambda s: s['sede']),
            'total_remitos': sum(r['remitos'] for r in rutas),
            'total_ejemplares_movidos': sum(r['ejemplares'] for r in rutas),
            'horas_promedio_transito_general': round(horas_totales / cantidad, 2) if cantidad else None,
        }
