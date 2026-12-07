import { useState } from 'react'
import { useDatos } from '../hooks'
import { useSesion } from '../sesion'
import { etiqueta, fecha, fechaHora, horas, pesos, porcentaje } from '../formato'
import Tabla from '../componentes/Tabla'
import { Alerta, Barra, Cargando, Indicador, Insignia, Pestanas } from '../componentes/ui'

const REPORTES = [
  ['prestamos-activos', '1 · Préstamos activos y en tránsito', ['ADMIN', 'BIBLIOTECARIO']],
  ['vencidos-multas', '2 · Vencidos y multas', ['ADMIN', 'BIBLIOTECARIO']],
  ['envios-incidencias', '3 · Envíos e incidencias', ['ADMIN', 'LOGISTICA']],
  ['movimiento-sedes', '4 · Movimiento entre sedes', ['ADMIN', 'LOGISTICA']],
]

// QA-12: un valor que empieza con = + - @ (o tabulación / retorno) se abriría en
// Excel como fórmula. El apóstrofo lo fuerza a texto. Los números no se tocan.
export function neutralizarFormula(valor) {
  if (typeof valor === 'number') return String(valor)
  const texto = String(valor ?? '')
  return /^[=+\-@\t\r]/.test(texto) ? `'${texto}` : texto
}

// Descarga una tabla como CSV (separador ; para abrirlo directo en Excel en español).
function descargarCsv(nombre, filas, columnas) {
  const escapar = (valor) => `"${neutralizarFormula(valor).replaceAll('"', '""')}"`
  const lineas = [columnas.map(([titulo]) => escapar(titulo)).join(';'),
    ...filas.map((fila) => columnas.map(([, obtener]) => escapar(obtener(fila))).join(';'))]
  const archivo = new Blob(['﻿' + lineas.join('\r\n')], { type: 'text/csv;charset=utf-8' })
  const enlace = document.createElement('a')
  enlace.href = URL.createObjectURL(archivo)
  enlace.download = `${nombre}.csv`
  enlace.click()
  URL.revokeObjectURL(enlace.href)
}

function BotonCsv({ nombre, filas, columnas }) {
  if (!filas?.length) return null
  return <button className="boton boton-chico" onClick={() => descargarCsv(nombre, filas, columnas)}>Descargar CSV</button>
}

function Seccion({ titulo, descripcion, accion, children }) {
  return (
    <section className="tarjeta separado">
      <div className="tarjeta-titulo"><div><h2>{titulo}</h2>{descripcion && <p>{descripcion}</p>}</div>{accion}</div>
      {children}
    </section>
  )
}

// 1 ---------------------------------------------------------------------------
function PrestamosActivos({ datos }) {
  const maximo = Math.max(1, ...datos.resumen_por_estado.map((r) => r.cantidad))
  const columnasCsv = [['Préstamo', (p) => p.nro_prestamo], ['Tipo', (p) => etiqueta(p.tipo)], ['Socio', (p) => p.socio],
    ['Libro', (p) => p.titulo], ['Origen', (p) => p.sede_origen], ['Destino', (p) => p.sede_destino],
    ['Estado', (p) => etiqueta(p.estado)], ['Vence', (p) => p.fecha_vencimiento]]
  return (
    <>
      <div className="grilla grilla-4">
        <Indicador etiqueta="Préstamos abiertos" valor={datos.total_prestamos_abiertos} destacado />
        <Indicador etiqueta="Locales" valor={datos.total_locales} />
        <Indicador etiqueta="Interbibliotecarios" valor={datos.total_interbibliotecarios} />
        <Indicador etiqueta="Ejemplares en tránsito" valor={datos.total_ejemplares_en_transito} />
      </div>
      <Seccion titulo="Préstamos por estado">
        <Tabla filas={datos.resumen_por_estado} clave="estado" columnas={[
          { titulo: 'Estado', render: (r) => <Insignia valor={r.estado} /> },
          { titulo: 'Cantidad', campo: 'cantidad', clase: 'numero' },
          { titulo: '', render: (r) => <Barra valor={r.cantidad} maximo={maximo} /> },
        ]} />
      </Seccion>
      <Seccion titulo="Material en tránsito" descripcion="Ejemplares en remitos despachados o arribados">
        <Tabla filas={datos.material_en_transito} vacio="No hay material viajando en este momento" columnas={[
          { titulo: 'Remito', campo: 'nro_remito' },
          { titulo: 'Ruta', render: (m) => `${m.sede_origen} → ${m.sede_destino}` },
          { titulo: 'Ejemplar', render: (m) => <>{m.titulo}<span className="secundario">{m.codigo_inventario}</span></> },
          { titulo: 'Despachado', render: (m) => fechaHora(m.fecha_despacho) },
          { titulo: 'Estado', render: (m) => <Insignia valor={m.estado_actual} /> },
        ]} />
      </Seccion>
      <Seccion titulo="Detalle de préstamos abiertos" accion={<BotonCsv nombre="prestamos-activos" filas={datos.prestamos} columnas={columnasCsv} />}>
        <Tabla filas={datos.prestamos} clave="id_prestamo" columnas={[
          { titulo: 'Préstamo', campo: 'nro_prestamo' },
          { titulo: 'Socio', campo: 'socio' },
          { titulo: 'Libro', campo: 'titulo' },
          { titulo: 'Ruta', render: (p) => (p.tipo === 'LOCAL' ? `${p.sede_origen} (local)` : `${p.sede_origen} → ${p.sede_destino}`) },
          { titulo: 'Vence', render: (p) => fecha(p.fecha_vencimiento) },
          { titulo: 'Estado', render: (p) => <Insignia valor={p.estado} /> },
        ]} />
      </Seccion>
    </>
  )
}

// 2 ---------------------------------------------------------------------------
function VencidosMultas({ datos }) {
  const maximo = Math.max(1, ...datos.multas_por_socio.map((m) => m.total))
  return (
    <>
      <div className="grilla grilla-4">
        <Indicador etiqueta="Préstamos vencidos" valor={datos.total_vencidos} destacado />
        <Indicador etiqueta="Multa estimada por atraso" valor={pesos(datos.multa_estimada_total)} detalle="Si se devolvieran hoy" />
        <Indicador etiqueta="Multas pendientes" valor={pesos(datos.multas_pendiente)} />
        <Indicador etiqueta="Multas cobradas" valor={pesos(datos.multas_pagado)} />
      </div>
      <Seccion titulo="Préstamos vencidos" descripcion="Ordenados por días de atraso"
        accion={<BotonCsv nombre="prestamos-vencidos" filas={datos.vencidos} columnas={[
          ['Préstamo', (p) => p.nro_prestamo], ['Socio', (p) => p.socio], ['Libro', (p) => p.titulo],
          ['Sede', (p) => p.sede_destino], ['Venció', (p) => p.fecha_vencimiento], ['Días de atraso', (p) => p.dias_atraso],
          ['Multa estimada', (p) => p.multa_estimada]]} />}>
        <Tabla filas={datos.vencidos} clave="id_prestamo" vacio="No hay préstamos vencidos" columnas={[
          { titulo: 'Préstamo', campo: 'nro_prestamo' },
          { titulo: 'Socio', render: (p) => <>{p.socio}<span className="secundario">{p.nro_socio}</span></> },
          { titulo: 'Libro', campo: 'titulo' },
          { titulo: 'Sede', campo: 'sede_destino' },
          { titulo: 'Venció', render: (p) => fecha(p.fecha_vencimiento) },
          { titulo: 'Atraso', clase: 'numero', render: (p) => <span className="texto-peligro negrita">{p.dias_atraso} días</span> },
          { titulo: 'Multa estimada', clase: 'numero', render: (p) => pesos(p.multa_estimada) },
        ]} />
      </Seccion>
      <Seccion titulo="Multas acumuladas por socio" descripcion={`Total emitido: ${pesos(datos.multas_total)}`}
        accion={<BotonCsv nombre="multas-por-socio" filas={datos.multas_por_socio} columnas={[
          ['Socio', (m) => m.socio], ['Número', (m) => m.nro_socio], ['Multas', (m) => m.cantidad],
          ['Total', (m) => m.total], ['Pendiente', (m) => m.pendiente], ['Pagado', (m) => m.pagado]]} />}>
        <Tabla filas={datos.multas_por_socio} clave="id_socio" vacio="No hay multas emitidas" columnas={[
          { titulo: 'Socio', render: (m) => <>{m.socio}<span className="secundario">{m.nro_socio} · {etiqueta(m.estado)}</span></> },
          { titulo: 'Multas', campo: 'cantidad', clase: 'numero' },
          { titulo: 'Total', clase: 'numero', render: (m) => pesos(m.total) },
          { titulo: '', render: (m) => <Barra valor={m.total} maximo={maximo} acento /> },
          { titulo: 'Pendiente', clase: 'numero', render: (m) => <span className={m.pendiente ? 'texto-peligro negrita' : ''}>{pesos(m.pendiente)}</span> },
          { titulo: 'Pagado', clase: 'numero', render: (m) => pesos(m.pagado) },
        ]} />
      </Seccion>
    </>
  )
}

// 3 ---------------------------------------------------------------------------
function EnviosIncidencias({ datos }) {
  const maximoIncidencias = Math.max(1, ...datos.incidencias_por_tipo.map((i) => i.cantidad))
  return (
    <>
      <div className="grilla grilla-4">
        <Indicador etiqueta="Tasa de envíos exitosos" valor={porcentaje(datos.tasa_exito)} destacado
          detalle={`${datos.remitos_exitosos} de ${datos.remitos_finalizados} remitos finalizados`} />
        <Indicador etiqueta="Con incidencias" valor={datos.remitos_con_incidencias} />
        <Indicador etiqueta="Extraviados" valor={datos.remitos_extraviados} />
        <Indicador etiqueta="Ejemplares conformes" valor={porcentaje(datos.tasa_ejemplares_conformes)}
          detalle={`${datos.ejemplares_conformes} de ${datos.ejemplares_revisados} revisados`} />
      </div>
      <div className="grilla grilla-2">
        <Seccion titulo="Por sede de origen" accion={<BotonCsv nombre="envios-por-sede" filas={datos.por_sede_origen} columnas={[
          ['Sede', (s) => s.sede_origen], ['Finalizados', (s) => s.finalizados], ['Exitosos', (s) => s.exitosos],
          ['Con incidencias', (s) => s.con_incidencias], ['Extraviados', (s) => s.extraviados], ['Tasa de éxito %', (s) => s.tasa_exito]]} />}>
          <Tabla filas={datos.por_sede_origen} clave="id_sede" vacio="Sin envíos finalizados en el período" columnas={[
            { titulo: 'Sede', campo: 'sede_origen' },
            { titulo: 'Finalizados', campo: 'finalizados', clase: 'numero' },
            { titulo: 'Exitosos', campo: 'exitosos', clase: 'numero' },
            { titulo: 'Incid.', campo: 'con_incidencias', clase: 'numero' },
            { titulo: 'Extrav.', campo: 'extraviados', clase: 'numero' },
            { titulo: 'Tasa', clase: 'numero', render: (s) => porcentaje(s.tasa_exito) },
          ]} />
        </Seccion>
        <Seccion titulo="Incidencias en la recepción" descripcion="Resultado de la revisión de cada ejemplar">
          <Tabla filas={datos.incidencias_por_tipo} clave="tipo" columnas={[
            { titulo: 'Tipo', render: (i) => <Insignia valor={i.tipo} /> },
            { titulo: 'Ejemplares', campo: 'cantidad', clase: 'numero' },
            { titulo: '', render: (i) => <Barra valor={i.cantidad} maximo={maximoIncidencias} acento /> },
          ]} />
        </Seccion>
      </div>
      <Seccion titulo="Remitos por estado">
        <Tabla filas={datos.remitos_por_estado} clave="estado" columnas={[
          { titulo: 'Estado', render: (r) => <Insignia valor={r.estado} /> },
          { titulo: 'Cantidad', campo: 'cantidad', clase: 'numero' },
        ]} />
      </Seccion>
    </>
  )
}

// 4 ---------------------------------------------------------------------------
function MovimientoSedes({ datos }) {
  const maximo = Math.max(1, ...datos.rutas.map((r) => r.ejemplares))
  const maximoHoras = Math.max(1, ...datos.rutas.map((r) => r.horas_promedio_transito || 0))
  return (
    <>
      <div className="grilla grilla-3">
        <Indicador etiqueta="Remitos despachados" valor={datos.total_remitos} />
        <Indicador etiqueta="Ejemplares movidos" valor={datos.total_ejemplares_movidos} />
        <Indicador etiqueta="Tránsito promedio" valor={horas(datos.horas_promedio_transito_general)} destacado
          detalle="Del despacho al arribo, según el historial del remito" />
      </div>
      <Seccion titulo="Envíos por ruta" descripcion="Origen → destino"
        accion={<BotonCsv nombre="movimiento-entre-sedes" filas={datos.rutas} columnas={[
          ['Origen', (r) => r.sede_origen], ['Destino', (r) => r.sede_destino], ['Remitos', (r) => r.remitos],
          ['Envíos', (r) => r.envios], ['Retornos', (r) => r.retornos], ['Ejemplares', (r) => r.ejemplares],
          ['Horas promedio de tránsito', (r) => r.horas_promedio_transito]]} />}>
        <Tabla filas={datos.rutas} vacio="No hay remitos despachados en el período" columnas={[
          { titulo: 'Ruta', render: (r) => <span className="negrita">{r.sede_origen} → {r.sede_destino}</span> },
          { titulo: 'Remitos', campo: 'remitos', clase: 'numero' },
          { titulo: 'Envíos', campo: 'envios', clase: 'numero' },
          { titulo: 'Retornos', campo: 'retornos', clase: 'numero' },
          { titulo: 'Ejemplares', campo: 'ejemplares', clase: 'numero' },
          { titulo: '', render: (r) => <Barra valor={r.ejemplares} maximo={maximo} /> },
          { titulo: 'Tránsito prom.', clase: 'numero', render: (r) => horas(r.horas_promedio_transito) },
          { titulo: '', render: (r) => (r.horas_promedio_transito ? <Barra valor={r.horas_promedio_transito} maximo={maximoHoras} acento /> : null) },
        ]} />
      </Seccion>
      <Seccion titulo="Ejemplares enviados y recibidos por sede">
        <Tabla filas={datos.por_sede} clave="id_sede" columnas={[
          { titulo: 'Sede', campo: 'sede' },
          { titulo: 'Enviados', campo: 'enviados', clase: 'numero' },
          { titulo: 'Recibidos', campo: 'recibidos', clase: 'numero' },
          { titulo: 'Saldo', clase: 'numero', render: (s) => s.recibidos - s.enviados },
        ]} />
      </Seccion>
    </>
  )
}

const VISTAS = {
  'prestamos-activos': PrestamosActivos,
  'vencidos-multas': VencidosMultas,
  'envios-incidencias': EnviosIncidencias,
  'movimiento-sedes': MovimientoSedes,
}

// Cada reporte se monta con key propia: arranca sin datos del reporte anterior.
function ReporteActivo({ activo, consulta }) {
  const reporte = useDatos(`/reportes/${activo}`, consulta)
  const Vista = VISTAS[activo]
  return (
    <div className="separado">
      <div className="fila" style={{ justifyContent: 'space-between' }}>
        <span className="texto-tenue">{reporte.datos?.generado ? `Generado el ${fechaHora(reporte.datos.generado)}` : ''}</span>
        <button className="boton boton-chico" onClick={reporte.recargar}>Actualizar</button>
      </div>
      {reporte.error && <Alerta error={reporte.error} />}
      {reporte.cargando && !reporte.datos && <Cargando />}
      {reporte.datos && <Vista datos={reporte.datos} />}
    </div>
  )
}

export default function Reportes() {
  const { usuario } = useSesion()
  const disponibles = REPORTES.filter(([, , roles]) => roles.includes(usuario.rol))
  const [activo, setActivo] = useState(disponibles[0][0])
  const [filtros, setFiltros] = useState({ id_sede: '', desde: '', hasta: '' })
  const porPeriodo = ['envios-incidencias', 'movimiento-sedes'].includes(activo)
  const consulta = porPeriodo ? { desde: filtros.desde, hasta: filtros.hasta } : { id_sede: filtros.id_sede }
  const sedes = useDatos('/sedes', {}, { inicial: [] })
  const cambiar = (clave) => (e) => setFiltros({ ...filtros, [clave]: e.target.value })

  return (
    <>
      <div className="encabezado">
        <div><h1>Reportes</h1><p>Información de gestión de la red.</p></div>
      </div>
      <Pestanas activa={activo} onCambiar={setActivo} opciones={disponibles.map(([clave, texto]) => [clave, texto])} />
      <section className="tarjeta">
        <div className="filtros" style={{ borderRadius: 'var(--radio)', borderBottom: 'none' }}>
          {porPeriodo ? (
            <>
              <div className="campo"><label htmlFor="desde">Emitidos desde</label><input id="desde" type="date" value={filtros.desde} onChange={cambiar('desde')} /></div>
              <div className="campo"><label htmlFor="hasta">Hasta</label><input id="hasta" type="date" value={filtros.hasta} onChange={cambiar('hasta')} /></div>
            </>
          ) : (
            <div className="campo">
              <label htmlFor="sede-reporte">Sede</label>
              <select id="sede-reporte" value={filtros.id_sede} onChange={cambiar('id_sede')}>
                <option value="">Toda la red</option>
                {sedes.datos.map((s) => <option key={s.id_sede} value={s.id_sede}>{s.nombre}</option>)}
              </select>
            </div>
          )}
        </div>
      </section>
      <ReporteActivo key={activo} activo={activo} consulta={consulta} />
    </>
  )
}
