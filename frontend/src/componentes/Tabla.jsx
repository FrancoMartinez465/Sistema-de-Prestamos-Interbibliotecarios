import { Alerta, Cargando, Vacio } from './ui'

// columnas: [{ titulo, campo, render: (fila) => ..., clase: 'numero' }]
export default function Tabla({ columnas, filas, cargando, error, clave, vacio, onFila }) {
  if (error) return <div className="tarjeta-cuerpo"><Alerta error={error} /></div>
  if (cargando && !filas) return <Cargando />
  if (!filas || filas.length === 0) return <Vacio titulo={vacio || 'No hay registros para mostrar'} />

  return (
    <div className="tabla-contenedor">
      <table>
        <thead>
          <tr>
            {columnas.map((columna) => (
              <th key={columna.titulo} className={columna.clase}>{columna.titulo}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {filas.map((fila, indice) => (
            <tr key={clave ? fila[clave] : indice} onClick={onFila ? () => onFila(fila) : undefined}
              style={onFila ? { cursor: 'pointer' } : undefined}>
              {columnas.map((columna) => (
                <td key={columna.titulo} className={columna.clase}>
                  {columna.render ? columna.render(fila) : (fila[columna.campo] ?? '—')}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
