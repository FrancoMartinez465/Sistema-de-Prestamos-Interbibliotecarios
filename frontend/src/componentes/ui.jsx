import { useState } from 'react'
import { etiqueta, tono } from '../formato'

export function Insignia({ valor, texto }) {
  return <span className={`insignia ${tono(valor)}`}>{texto ?? etiqueta(valor)}</span>
}

export function Alerta({ error, tipo = 'error', children }) {
  if (!error && !children) return null
  return (
    <div className={`alerta alerta-${tipo}`} role={tipo === 'error' ? 'alert' : 'status'}>
      <div>
        {children ?? error.message}
        {error?.codigo && <span className="codigo">{error.codigo}</span>}
      </div>
    </div>
  )
}

export function Vacio({ titulo = 'No hay datos para mostrar', children }) {
  return (
    <div className="vacio">
      <strong>{titulo}</strong>
      {children}
    </div>
  )
}

export function Cargando({ texto = 'Cargando…' }) {
  return <div className="cargando">{texto}</div>
}

export function Indicador({ etiqueta: titulo, valor, detalle, destacado }) {
  return (
    <div className={`indicador ${destacado ? 'destacado' : ''}`}>
      <div className="indicador-etiqueta">{titulo}</div>
      <div className="indicador-valor">{valor}</div>
      {detalle && <div className="indicador-detalle">{detalle}</div>}
    </div>
  )
}

export function Datos({ items }) {
  return (
    <dl className="datos">
      {items.filter(Boolean).map(([titulo, valor]) => (
        <div className="dato" key={titulo}>
          <dt>{titulo}</dt>
          <dd>{valor ?? '—'}</dd>
        </div>
      ))}
    </dl>
  )
}

export function Pestanas({ opciones, activa, onCambiar }) {
  return (
    <div className="pestanas" role="tablist">
      {opciones.map(([clave, texto]) => (
        <button key={clave} type="button" role="tab" aria-selected={activa === clave}
          className={`pestana ${activa === clave ? 'activa' : ''}`} onClick={() => onCambiar(clave)}>
          {texto}
        </button>
      ))}
    </div>
  )
}

export function Barra({ valor, maximo, acento }) {
  const ancho = maximo ? Math.min(100, Math.round((100 * valor) / maximo)) : 0
  return (
    <div className={`barra ${acento ? 'acento' : ''}`} title={`${valor}`}>
      <span style={{ width: `${ancho}%` }} />
    </div>
  )
}

// E2E-02: las acciones que no se pueden deshacer piden un segundo clic.
export function BotonConfirmar({ texto, pregunta, confirmar = 'Sí, confirmar', onConfirmar, disabled, chico }) {
  const [preguntando, setPreguntando] = useState(false)
  const tamanio = chico ? 'boton-chico' : ''
  if (!preguntando) {
    return <button type="button" className={`boton boton-peligro ${tamanio}`} disabled={disabled}
      onClick={() => setPreguntando(true)}>{texto}</button>
  }
  return (
    <span className="confirmacion" role="group" aria-label={pregunta}>
      <span className="confirmacion-pregunta">{pregunta}</span>
      <button type="button" className={`boton ${tamanio}`} onClick={() => setPreguntando(false)}>No</button>
      <button type="button" className={`boton boton-peligro ${tamanio}`} disabled={disabled}
        onClick={() => { setPreguntando(false); onConfirmar() }}>{confirmar}</button>
    </span>
  )
}
