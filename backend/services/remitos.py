"""Proceso 5: empaquetar, despachar y recibir ejemplares con remito y trazabilidad.

Cada operación sobre un remito sigue el mismo recorrido, en una sola
transacción:
1. se reconstruye el Remito con su estado guardado;
2. se pide la operación al remito: el estado (patrón State) decide si la
   admite y cuál es el estado siguiente;
3. se aplican los efectos sobre ejemplares y préstamos;
4. se guarda el estado nuevo y una fila de historial por cada transición
   (trazabilidad del remito en todo el trayecto).
Las notificaciones (Observer) se emiten después del commit (decisión 31).
"""
import reloj
from database.conexion import transaccion
from excepciones import DatosInvalidos, ReglaNegocio
from models.remito import Remito
from services import reglas
from services import validaciones as v

ESTADOS = ('GENERADO', 'EMPAQUETADO', 'DESPACHADO', 'ARRIBADO', 'RECIBIDO_CONFORME',
           'RECIBIDO_CON_INCIDENCIAS', 'EXTRAVIADO', 'ANULADO', 'ABIERTOS')
RESULTADOS_RECEPCION = ('CONFORME', 'DANIADO', 'EXTRAVIADO', 'DESTRUIDO')


class RemitoService:
    def __init__(self, db_path, remito_dao, detalle_dao, historial_dao, prestamo_dao, ejemplar_dao,
                 sede_dao, ejemplar_service, notificaciones):
        self.db_path = db_path
        self.remito_dao = remito_dao
        self.detalle_dao = detalle_dao
        self.historial_dao = historial_dao
        self.prestamo_dao = prestamo_dao
        self.ejemplar_dao = ejemplar_dao
        self.sede_dao = sede_dao
        self.ejemplares = ejemplar_service
        self.notificaciones = notificaciones

    # ---------------------------------------------------------------- consultas
    def listar(self, filtros):
        return self.remito_dao.listar(
            estado=v.opcion(filtros, 'estado', ESTADOS, obligatorio=False),
            tipo=v.opcion(filtros, 'tipo', ('ENVIO', 'RETORNO'), obligatorio=False),
            id_sede=v.entero(filtros, 'id_sede', obligatorio=False))

    def obtener(self, id_remito):
        remito = reglas.obtener_o_error(self.remito_dao, id_remito, 'remito')
        remito['detalles'] = self.detalle_dao.listar(id_remito=id_remito)
        remito['historial'] = self.historial_dao.listar(id_remito=id_remito)
        return remito

    def historial(self, id_remito):
        reglas.obtener_o_error(self.remito_dao, id_remito, 'remito')
        return self.historial_dao.listar(id_remito=id_remito)

    # -------------------------------------------------------------------- alta
    def crear(self, datos, sesion):
        tipo = v.opcion(datos, 'tipo', ('ENVIO', 'RETORNO'), obligatorio=False, defecto='ENVIO')
        id_sede_origen = v.entero(datos, 'id_sede_origen', obligatorio=False) or sesion['id_sede']
        id_sede_destino = v.entero(datos, 'id_sede_destino')
        if id_sede_origen != sesion['id_sede']:
            raise ReglaNegocio('SEDE_INCORRECTA', 'Un remito lo genera la logística de la sede de origen')
        if id_sede_origen == id_sede_destino:
            raise ReglaNegocio('MISMA_SEDE', 'La sede de origen y la de destino deben ser distintas')
        ids = v.lista_enteros(datos, 'prestamos' if tipo == 'ENVIO' else 'ejemplares')
        with transaccion(self.db_path) as cx:
            reglas.exigir_sede_activa(self.sede_dao, id_sede_origen, cx)
            reglas.exigir_sede_activa(self.sede_dao, id_sede_destino, cx)
            if tipo == 'ENVIO':
                items = [self._item_envio(cx, i, id_sede_origen, id_sede_destino) for i in ids]
            else:
                items = [self._item_retorno(cx, i, id_sede_origen, id_sede_destino) for i in ids]

            remito = Remito()  # estado inicial: GENERADO
            remito.id_remito = self.remito_dao.crear({
                'nro_remito': self.remito_dao.siguiente_numero(cx), 'tipo': tipo,
                'id_sede_origen': id_sede_origen, 'id_sede_destino': id_sede_destino,
                'fecha_emision': remito.fecha_emision, 'estado_actual': remito.estado_actual,
                'transportista': v.texto(datos, 'transportista', obligatorio=False),
                'observaciones': v.texto(datos, 'observaciones', obligatorio=False),
            }, cx)
            self._guardar_historial(cx, remito, id_sede_origen, sesion, 'Remito generado')
            for ejemplar, prestamo in items:
                self.detalle_dao.crear({'id_remito': remito.id_remito, 'id_ejemplar': ejemplar['id_ejemplar'],
                                        'id_prestamo': prestamo['id_prestamo']}, cx)
                if tipo == 'ENVIO':
                    self.prestamo_dao.actualizar(prestamo['id_prestamo'], {'estado': 'EN_PREPARACION'}, cx)
        return self.obtener(remito.id_remito)

    def _item_envio(self, cx, id_prestamo, origen, destino):
        prestamo = reglas.obtener_o_error(self.prestamo_dao, id_prestamo, 'prestamo', cx)
        nro = prestamo['nro_prestamo']
        if prestamo['tipo'] != 'INTERBIBLIOTECARIO':
            raise ReglaNegocio('PRESTAMO_NO_INTERBIBLIOTECARIO', f'El préstamo {nro} es local: no viaja')
        if prestamo['estado'] != 'SOLICITADO':
            raise ReglaNegocio('PRESTAMO_NO_DESPACHABLE',
                               f'El préstamo {nro} está {prestamo["estado"]}; solo se envían préstamos SOLICITADOS')
        if prestamo['id_sede_origen'] != origen or prestamo['id_sede_destino'] != destino:
            raise ReglaNegocio('PRESTAMO_FUERA_DE_RUTA',
                               f'El préstamo {nro} va de {prestamo["sede_origen"]} a {prestamo["sede_destino"]}')
        ejemplar = self.ejemplar_dao.obtener_por_id(prestamo['id_ejemplar'], cx)
        self._exigir_fuera_de_otro_remito(cx, ejemplar)
        return ejemplar, prestamo

    def _item_retorno(self, cx, id_ejemplar, origen, destino):
        ejemplar = reglas.obtener_o_error(self.ejemplar_dao, id_ejemplar, 'ejemplar', cx)
        codigo = ejemplar['codigo_inventario']
        if ejemplar['estado_circulacion'] != 'PENDIENTE_RETORNO':
            raise ReglaNegocio('EJEMPLAR_NO_RETORNABLE',
                               f'El ejemplar {codigo} no está pendiente de retorno')
        if ejemplar['id_sede_actual'] != origen or ejemplar['id_sede_propietaria'] != destino:
            raise ReglaNegocio('EJEMPLAR_FUERA_DE_RUTA',
                               f'El ejemplar {codigo} está en {ejemplar["sede_actual"]} y pertenece a '
                               f'{ejemplar["sede_propietaria"]}')
        self._exigir_fuera_de_otro_remito(cx, ejemplar)
        return ejemplar, self.prestamo_dao.ultimo_por_ejemplar(id_ejemplar, cx)

    def _exigir_fuera_de_otro_remito(self, cx, ejemplar):
        otro = self.detalle_dao.ejemplar_en_remito_abierto(ejemplar['id_ejemplar'], cx)
        if otro:
            raise ReglaNegocio('EJEMPLAR_EN_OTRO_REMITO',
                               f'El ejemplar {ejemplar["codigo_inventario"]} ya viaja en el remito {otro["nro_remito"]}')

    # -------------------------------------------------------------- operaciones
    def empaquetar(self, id_remito, datos, sesion):
        return self._operar(id_remito, sesion, 'origen', datos, lambda cx, r, f, d, p: r.empaquetar())

    def despachar(self, id_remito, datos, sesion):
        return self._operar(id_remito, sesion, 'origen', datos,
                            lambda cx, r, f, d, p: self._despachar(cx, r, f, d, sesion))

    def arribar(self, id_remito, datos, sesion):
        return self._operar(id_remito, sesion, 'destino', datos, lambda cx, r, f, d, p: r.arribar())

    def recibir(self, id_remito, datos, sesion):
        recepciones = self._leer_recepciones(datos)
        return self._operar(id_remito, sesion, 'destino', datos,
                            lambda cx, r, f, d, p: self._recibir(cx, r, f, d, p, recepciones, sesion))

    def anular(self, id_remito, datos, sesion):
        return self._operar(id_remito, sesion, 'origen', datos, self._anular)

    def extraviar(self, id_remito, datos, sesion):
        return self._operar(id_remito, sesion, 'origen', datos,
                            lambda cx, r, f, d, p: self._extraviar(cx, r, f, d, p, sesion))

    def _operar(self, id_remito, sesion, lado, datos, operacion):
        observacion = v.texto(datos or {}, 'observacion', obligatorio=False)
        pendientes = []
        with transaccion(self.db_path) as cx:
            fila = reglas.obtener_o_error(self.remito_dao, id_remito, 'remito', cx)
            id_sede = fila['id_sede_origen'] if lado == 'origen' else fila['id_sede_destino']
            if sesion['id_sede'] != id_sede:
                nombre = fila['sede_origen'] if lado == 'origen' else fila['sede_destino']
                raise ReglaNegocio('SEDE_INCORRECTA',
                                   f'Esta operación la registra la logística de la sede {nombre}')
            remito = Remito.desde_registro(fila)
            detalles = self.detalle_dao.listar(id_remito=id_remito, cx=cx)
            operacion(cx, remito, fila, detalles, pendientes)
            self.remito_dao.actualizar(id_remito, {
                'estado_actual': remito.estado_actual,
                'fecha_despacho': remito.fecha_despacho,
                'fecha_recepcion': remito.fecha_recepcion,
            }, cx)
            self._guardar_historial(cx, remito, id_sede, sesion, observacion)
        self.notificaciones.notificar(pendientes)
        return self.obtener(id_remito)

    def _guardar_historial(self, cx, remito, id_sede, sesion, observacion):
        for transicion in remito.transiciones:
            self.historial_dao.crear(dict(transicion, id_remito=remito.id_remito, id_sede=id_sede,
                                          id_empleado=sesion['id_empleado'], observacion=observacion), cx)

    # ----------------------------------------------------- efectos de cada paso
    def _despachar(self, cx, remito, fila, detalles, sesion):
        remito.despachar()
        # No iniciar envíos hacia o desde una sede dada de baja.
        reglas.exigir_sede_activa(self.sede_dao, fila['id_sede_origen'], cx)
        reglas.exigir_sede_activa(self.sede_dao, fila['id_sede_destino'], cx)
        es_envio = fila['tipo'] == 'ENVIO'
        for detalle in detalles:
            ejemplar = self.ejemplar_dao.obtener_por_id(detalle['id_ejemplar'], cx)
            self.ejemplares.registrar_cambio(
                cx, ejemplar, 'EN_TRANSITO' if es_envio else 'EN_TRANSITO_RETORNO',
                sesion['id_empleado'], id_sede=fila['id_sede_origen'],
                motivo=f'Despachado en el remito {fila["nro_remito"]}')
            if es_envio:
                self.prestamo_dao.actualizar(detalle['id_prestamo'], {'estado': 'EN_TRANSITO'}, cx)

    def _anular(self, cx, remito, fila, detalles, pendientes):
        remito.anular()
        if fila['tipo'] == 'ENVIO':
            # Los préstamos vuelven a quedar listos para otro remito.
            for detalle in detalles:
                self.prestamo_dao.actualizar(detalle['id_prestamo'], {'estado': 'SOLICITADO'}, cx)

    def _extraviar(self, cx, remito, fila, detalles, pendientes, sesion):
        remito.extraviar()
        for detalle in detalles:
            self.detalle_dao.actualizar(detalle['id_detalle'], {'estado_recepcion': 'EXTRAVIADO'}, cx)
            ejemplar = self.ejemplar_dao.obtener_por_id(detalle['id_ejemplar'], cx)
            self.ejemplares.registrar_cambio(cx, ejemplar, 'EXTRAVIADO', sesion['id_empleado'],
                                             id_sede=fila['id_sede_origen'],
                                             motivo=f'Remito {fila["nro_remito"]} extraviado')
            if fila['tipo'] == 'ENVIO':
                self._cancelar_prestamo(cx, detalle['id_prestamo'], pendientes,
                                        'el envío del ejemplar se extravió')

    def _cancelar_prestamo(self, cx, id_prestamo, pendientes, motivo):
        """Cancela el préstamo por una incidencia del envío y avisa al socio (QA-22)."""
        self.prestamo_dao.actualizar(id_prestamo, {'estado': 'CANCELADO'}, cx)
        prestamo = self.prestamo_dao.obtener_por_id(id_prestamo, cx)
        self.notificaciones.agregar(
            pendientes, self.notificaciones.prestamo_observable(prestamo), 'PRESTAMO_CANCELADO',
            f'Se canceló el préstamo {prestamo["nro_prestamo"]} de "{prestamo["titulo"]}": {motivo}. '
            'Puede volver a solicitarlo o reservarlo.')

    @staticmethod
    def _leer_recepciones(datos):
        recepciones = {}
        for item in (datos or {}).get('recepciones') or []:
            if not isinstance(item, dict):
                raise DatosInvalidos('TIPO_INVALIDO', 'Cada recepción debe ser un objeto')
            id_detalle = v.entero(item, 'id_detalle')
            recepciones[id_detalle] = (
                v.opcion(item, 'estado_recepcion', RESULTADOS_RECEPCION, obligatorio=False, defecto='CONFORME'),
                v.texto(item, 'observaciones', obligatorio=False))
        return recepciones

    def _recibir(self, cx, remito, fila, detalles, pendientes, recepciones, sesion):
        ids = {d['id_detalle'] for d in detalles}
        ajenos = set(recepciones) - ids
        if ajenos:
            raise DatosInvalidos('DETALLE_INEXISTENTE',
                                 f'Los detalles {sorted(ajenos)} no pertenecen al remito')
        resultados = {d['id_detalle']: recepciones.get(d['id_detalle'], ('CONFORME', None)) for d in detalles}
        con_incidencias = any(estado != 'CONFORME' for estado, _ in resultados.values())
        remito.recibir(con_incidencias)
        for detalle in detalles:
            estado, observaciones = resultados[detalle['id_detalle']]
            self._aplicar_recepcion(cx, fila, detalle, estado, observaciones, pendientes, sesion)

    def _aplicar_recepcion(self, cx, fila, detalle, estado, observaciones, pendientes, sesion):
        """Revisión de recepción de un ejemplar (proceso opcional incluido)."""
        self.detalle_dao.actualizar(detalle['id_detalle'],
                                    {'estado_recepcion': estado, 'observaciones': observaciones}, cx)
        ejemplar = self.ejemplar_dao.obtener_por_id(detalle['id_ejemplar'], cx)
        destino = fila['id_sede_destino']
        es_envio = fila['tipo'] == 'ENVIO'
        id_empleado = sesion['id_empleado']
        motivo = f'Recepción del remito {fila["nro_remito"]}: {estado}'

        if estado == 'CONFORME':
            if es_envio:
                self.ejemplares.registrar_cambio(cx, ejemplar, 'EN_SEDE_DESTINO', id_empleado,
                                                 motivo=motivo, id_sede_actual=destino)
                self.prestamo_dao.actualizar(detalle['id_prestamo'], {'estado': 'LISTO_PARA_RETIRO'}, cx)
                prestamo = self.prestamo_dao.obtener_por_id(detalle['id_prestamo'], cx)
                self.notificaciones.agregar(
                    pendientes, self.notificaciones.prestamo_observable(prestamo), 'LISTO_PARA_RETIRO',
                    f'El libro "{prestamo["titulo"]}" ya está disponible para retirar en la sede '
                    f'{prestamo["sede_destino"]} (préstamo {prestamo["nro_prestamo"]}).')
            elif ejemplar['estado_fisico'] == 'DANIADO':
                self.ejemplares.registrar_cambio(cx, ejemplar, 'EN_REPARACION', id_empleado,
                                                 motivo=motivo, id_sede_actual=destino)
            else:
                self.ejemplares.liberar(cx, ejemplar, pendientes, id_empleado, motivo, id_sede_actual=destino)
            return

        if estado == 'DANIADO':
            self.ejemplares.registrar_cambio(cx, ejemplar, 'EN_REPARACION', id_empleado, motivo=motivo,
                                             estado_fisico='DANIADO', id_sede_actual=destino)
        elif estado == 'EXTRAVIADO':
            self.ejemplares.registrar_cambio(cx, ejemplar, 'EXTRAVIADO', id_empleado, id_sede=destino,
                                             motivo=motivo)
        else:  # DESTRUIDO
            self.ejemplares.registrar_cambio(cx, ejemplar, 'BAJA', id_empleado, motivo=motivo,
                                             estado_fisico='DESTRUIDO', id_sede_actual=destino)
        if es_envio:
            descripcion = {'DANIADO': 'dañado', 'EXTRAVIADO': 'extraviado', 'DESTRUIDO': 'destruido'}[estado]
            self._cancelar_prestamo(cx, detalle['id_prestamo'], pendientes,
                                    f'el ejemplar llegó {descripcion} a la sede de retiro')
