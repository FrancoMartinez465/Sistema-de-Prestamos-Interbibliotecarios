import { useState } from 'react'

// tipo: text | email | number | date | time | password | textarea | select | casillas
// opciones (select y casillas): [{ valor, texto }]
export function Campo({ etiqueta, nombre, valores, cambiar, tipo = 'text', opciones = [], obligatorio,
  ayuda, anchoCompleto, vacio = 'Seleccione…', ...resto }) {
  const valor = valores[nombre] ?? (tipo === 'casillas' ? [] : '')
  const id = `campo-${nombre}`

  let control
  if (tipo === 'select') {
    control = (
      <select id={id} value={valor} required={obligatorio} onChange={(e) => cambiar(nombre, e.target.value)} {...resto}>
        <option value="">{vacio}</option>
        {opciones.map((opcion) => <option key={opcion.valor} value={opcion.valor}>{opcion.texto}</option>)}
      </select>
    )
  } else if (tipo === 'textarea') {
    control = <textarea id={id} value={valor} required={obligatorio} onChange={(e) => cambiar(nombre, e.target.value)} {...resto} />
  } else if (tipo === 'casillas') {
    const alternar = (opcion) => cambiar(nombre, valor.includes(opcion)
      ? valor.filter((v) => v !== opcion) : [...valor, opcion])
    control = (
      <div className="casillas" id={id}>
        {opciones.map((opcion) => (
          <label key={opcion.valor} className="casilla">
            <input type="checkbox" checked={valor.includes(opcion.valor)} onChange={() => alternar(opcion.valor)} />
            {opcion.texto}
          </label>
        ))}
      </div>
    )
  } else {
    control = <input id={id} type={tipo} value={valor} required={obligatorio}
      onChange={(e) => cambiar(nombre, e.target.value)} {...resto} />
  }

  return (
    <div className={`campo ${anchoCompleto ? 'ancho-completo' : ''}`}>
      <label htmlFor={id}>{etiqueta}{obligatorio && <span className="obligatorio"> *</span>}</label>
      {control}
      {ayuda && <span className="ayuda">{ayuda}</span>}
    </div>
  )
}

export function useFormulario(inicial = {}) {
  const [valores, setValores] = useState(inicial)
  const cambiar = (nombre, valor) => setValores((actuales) => ({ ...actuales, [nombre]: valor }))
  return { valores, cambiar, setValores }
}

// Convierte los valores del formulario en el cuerpo JSON: vacíos -> se omiten,
// y los campos indicados se envían como números.
export function cuerpo(valores, numericos = []) {
  const resultado = {}
  Object.entries(valores).forEach(([clave, valor]) => {
    if (valor === '' || valor === null || valor === undefined) return
    if (numericos.includes(clave)) {
      resultado[clave] = Array.isArray(valor) ? valor.map(Number) : Number(valor)
    } else {
      resultado[clave] = valor
    }
  })
  return resultado
}
