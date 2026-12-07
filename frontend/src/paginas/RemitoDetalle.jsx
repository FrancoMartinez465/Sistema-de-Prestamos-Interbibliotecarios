import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { post } from '../api'
import { useDatos, useOperacion } from '../hooks'
import { useSesion } from '../sesion'
import { etiqueta, fechaHora, opciones } from '../formato'
import Tabla from '../componentes/Tabla'
import { Alerta, BotonConfirmar, Cargando, Datos, Insignia } from '../componentes/ui'

const CAMINO = ['GENERADO', 'EMPAQUETADO', 'DESPACHADO', 'ARRIBADO', 'RECIBIDO']
const RESULTADOS = opciones(['CONFORME', 'DANIADO', 'EXTRAVIADO', 'DESTRUIDO'])
const MENSAJES = {
  empaquetar: 'Remito empaquetado', despachar: 'Remito despachado: los ejemplares están en tránsito',
  arribar: 'Arribo registrado', recibir: 'Recepción registrada', anular: 'Remito anulado',
  extraviar: 'Remito declarado extraviado',
}

// Operaciones que admite cada estado (las mismas que el patrón State del backend)
// y qué sede las registra.
// E2E-02: operaciones que cierran el remito y no se pueden deshacer.
const IRREVERSIBLES = {
  anular: '¿Anular el remito? No se puede deshacer.',
  extraviar: '¿Declarar extraviado el remito? Sus préstamos se cancelan.',
}

const OPERACIONES = {
  GENERADO: [['empaquetar', 'Empaquetar', 'origen'], ['anular', 'Anular remito', 'origen']],
  EMPAQUETADO: [['despachar', 'Despachar', 'origen'], ['anular', 'Anular remito', 'origen']],
  DESPACHADO: [['arribar', 'Registrar arribo', 'destino'], ['extraviar', 'Declarar extraviado', 'origen']],
  ARRIBADO: [['recibir', 'Revisar y recibir', 'destino']],
}

function Recorrido({ estado, historial }) {
  const fallido = ['ANULADO', 'EXTRAVIADO'].includes(estado)
  const alcanzados = historial.map((h) => h.estado_nuevo)
  const indiceActual = estado.startsWith('RECIBIDO') ? 4 : CAMINO.indexOf(estado)
  const ultimoNormal = Math.max(...alcanzados.map((e) => (e.startsWith('RECIBIDO') ? 4 : CAMINO.indexOf(e))))
  return (
    <div className="pasos">
      {CAMINO.map((paso, indice) => {
        let clase = ''
        if (fallido) {
          if (indice <= ultimoNormal) clase = 'hecho'
          if (indice === ultimoNormal + 1) clase = 'fallido'
        } else if (indice < indiceActual) clase = 'hecho'
        else if (indice === indiceActual) clase = estado === 'RECIBIDO_CON_INCIDENCIAS' ? 'fallido' : (indice === 4 ? 'hecho' : 'actual')
        const texto = fallido && indice === ultimoNormal + 1 ? etiqueta(estado)
          : indice === 4 && estado.startsWith('RECIBIDO') ? etiqueta(estado) : etiqueta(paso === 'RECIBIDO' ? 'Recibido' : paso)
        return <div key={paso} className={`paso ${clase}`}>{texto}</div>
      })}
    </div>
  )
}

export default function RemitoDetalle() {
  const { id } = useParams()
  const { usuario, tieneRol } = useSesion()
  const { datos: remito, cargando, error: errorCarga, recargar } = useDatos(`/remitos/${id}`)
  const [observacion, setObservacion] = useState('')
  const [recibiendo, setRecibiendo] = useState(false)
  const [recepciones, setRecepciones] = useState({})
  const { ejecutar, procesando, error } = useOperacion()

  if (cargando && !remito) return <Cargando />
  if (errorCarga) return <Alerta error={errorCarga} />
  if (!remito) return null

  const sedeDe = { origen: remito.id_sede_origen, destino: remito.id_sede_destino }
  const nombreDe = { origen: remito.sede_origen, destino: remito.sede_destino }
  const acciones = (OPERACIONES[remito.estado_actual] || [])
  const mias = tieneRol('LOGISTICA') ? acciones.filter(([, , lado]) => sedeDe[lado] === usuario.id_sede) : []
  const ajenas = acciones.filter((a) => !mias.includes(a))

  async function operar(operacion, datos = {}) {
    const ok = await ejecutar(() => post(`/remitos/${id}/${operacion}`, { ...datos, observacion: observacion || undefined }),
      MENSAJES[operacion])
    if (!ok) return
    setObservacion('')
    setRecibiendo(false)
    recargar()
  }

  function confirmarRecepcion(evento) {
    evento.preventDefault()
    const lista = remito.detalles.map((d) => ({
      id_detalle: d.id_detalle,
      estado_recepcion: recepciones[d.id_detalle]?.estado || 'CONFORME',
      observaciones: recepciones[d.id_detalle]?.observaciones || undefined,
    }))
    operar('recibir', { recepciones: lista })
  }
  const cambiarRecepcion = (idDetalle, campo, valor) =>
    setRecepciones((actual) => ({ ...actual, [idDetalle]: { ...actual[idDetalle], [campo]: valor } }))

  return (
    <>
      <div className="encabezado">
        <div>
          <p><Link to="/remitos">← Remitos</Link></p>
          <h1 style={{ marginTop: 6 }}>Remito {remito.nro_remito}</h1>
          <p>{etiqueta(remito.tipo)} · {remito.sede_origen} → {remito.sede_destino}</p>
        </div>
        <Insignia valor={remito.estado_actual} />
      </div>

      <section className="tarjeta">
        <div className="tarjeta-cuerpo">
          <Recorrido estado={remito.estado_actual} historial={remito.historial} />
        </div>
      </section>

      <div className="grilla grilla-2 separado" style={{ alignItems: 'start' }}>
        <div>
          <section className="tarjeta">
            <div className="tarjeta-titulo"><h2>Datos del remito</h2></div>
            <div className="tarjeta-cuerpo">
              <Datos items={[
                ['Emitido', fechaHora(remito.fecha_emision)],
                ['Despachado', fechaHora(remito.fecha_despacho)],
                ['Recibido', fechaHora(remito.fecha_recepcion)],
                ['Transportista', remito.transportista],
                ['Ejemplares', remito.cantidad_ejemplares],
                ['Observaciones', remito.observaciones],
              ]} />
            </div>
          </section>

          {acciones.length > 0 && (
            <section className="tarjeta">
              <div className="tarjeta-titulo"><div><h2>Próximo paso</h2><p>Solo lo registra la logística de la sede que corresponde.</p></div></div>
              <div className="tarjeta-cuerpo">
                <Alerta error={error} />
                {mias.length > 0 && !recibiendo && (
                  <>
                    <div className="campo">
                      <label htmlFor="observacion">Observación (queda en el historial)</label>
                      <input id="observacion" value={observacion} onChange={(e) => setObservacion(e.target.value)} />
                    </div>
                    <div className="fila separado">
                      {mias.map(([operacion, texto]) => (IRREVERSIBLES[operacion]
                        ? <BotonConfirmar key={operacion} texto={texto} pregunta={IRREVERSIBLES[operacion]}
                          confirmar={`Sí, ${texto.toLowerCase()}`} disabled={procesando} onConfirmar={() => operar(operacion)} />
                        : <button key={operacion} disabled={procesando} className="boton boton-primario"
                          onClick={() => (operacion === 'recibir' ? setRecibiendo(true) : operar(operacion))}>
                          {texto}
                        </button>
                      ))}
                    </div>
                  </>
                )}
                {ajenas.length > 0 && (
                  <p className="texto-suave separado">
                    {ajenas.map(([, texto, lado]) => `${texto}: logística de ${nombreDe[lado]}`).join(' · ')}
                  </p>
                )}
              </div>
            </section>
          )}
        </div>

        <section className="tarjeta">
          <div className="tarjeta-titulo"><div><h2>Trazabilidad</h2><p>Historial inmutable de estados</p></div></div>
          <div className="tarjeta-cuerpo">
            <ol className="linea-tiempo">
              {remito.historial.map((h) => (
                <li key={h.id_historial}>
                  <div className="fila">
                    <Insignia valor={h.estado_nuevo} />
                    {h.estado_anterior && <span className="texto-tenue">desde {etiqueta(h.estado_anterior)}</span>}
                  </div>
                  <div className="momento">{fechaHora(h.fecha_hora)} · Sede {h.sede} · {h.empleado}</div>
                  {h.observacion && <div className="observacion">“{h.observacion}”</div>}
                </li>
              ))}
            </ol>
          </div>
        </section>
      </div>

      <section className="tarjeta separado">
        <div className="tarjeta-titulo">
          <div><h2>Contenido</h2><p>{recibiendo ? 'Revise cada ejemplar e indique cómo llegó.' : 'Ejemplares que viajan en este remito'}</p></div>
        </div>
        {recibiendo ? (
          <form onSubmit={confirmarRecepcion}>
            <Tabla filas={remito.detalles} clave="id_detalle" columnas={[
              { titulo: 'Ejemplar', render: (d) => <><code>{d.codigo_inventario}</code><span className="secundario">{d.titulo}</span></> },
              { titulo: 'Préstamo', campo: 'nro_prestamo' },
              { titulo: 'Llegó', render: (d) => (
                <select value={recepciones[d.id_detalle]?.estado || 'CONFORME'} style={{ minWidth: 140 }}
                  onChange={(e) => cambiarRecepcion(d.id_detalle, 'estado', e.target.value)}>
                  {RESULTADOS.map((o) => <option key={o.valor} value={o.valor}>{o.texto}</option>)}
                </select>) },
              { titulo: 'Observaciones', render: (d) => (
                <input value={recepciones[d.id_detalle]?.observaciones || ''} placeholder="Opcional"
                  onChange={(e) => cambiarRecepcion(d.id_detalle, 'observaciones', e.target.value)} />) },
            ]} />
            <div className="modal-pie">
              <button type="button" className="boton" onClick={() => setRecibiendo(false)}>Cancelar</button>
              <button className="boton boton-primario" disabled={procesando}>Confirmar recepción</button>
            </div>
          </form>
        ) : (
          <Tabla filas={remito.detalles} clave="id_detalle" columnas={[
            { titulo: 'Ejemplar', render: (d) => <><code>{d.codigo_inventario}</code><span className="secundario">{d.titulo}</span></> },
            { titulo: 'Préstamo', render: (d) => <>{d.nro_prestamo}<span className="secundario">{etiqueta(d.estado_prestamo)}</span></> },
            { titulo: 'Estado del ejemplar', render: (d) => <Insignia valor={d.estado_circulacion} /> },
            { titulo: 'Recepción', render: (d) => (d.estado_recepcion
              ? <><Insignia valor={d.estado_recepcion} />{d.observaciones && <span className="secundario">{d.observaciones}</span>}</> : '—') },
          ]} />
        )}
      </section>
    </>
  )
}
