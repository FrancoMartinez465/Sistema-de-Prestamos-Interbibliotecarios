import { useSearchParams } from 'react-router-dom'
import { useDatos } from '../hooks'
import Tabla from '../componentes/Tabla'
import { Barra, Indicador, Insignia } from '../componentes/ui'

export default function Disponibilidad() {
  const [parametros, setParametros] = useSearchParams()
  const filtros = { id_libro: parametros.get('id_libro') || '', id_sede: parametros.get('id_sede') || '' }
  const libros = useDatos('/libros', {}, { inicial: [] })
  const sedes = useDatos('/sedes', {}, { inicial: [] })
  const filas = useDatos('/disponibilidad', filtros)
  const cambiar = (clave) => (e) => {
    const nuevos = { ...filtros, [clave]: e.target.value }
    setParametros(Object.fromEntries(Object.entries(nuevos).filter(([, v]) => v)))
  }

  const datos = filas.datos || []
  const total = datos.reduce((suma, f) => suma + f.total, 0)
  const disponibles = datos.reduce((suma, f) => suma + f.disponibles, 0)
  const prestados = datos.reduce((suma, f) => suma + f.prestados, 0)
  const fuera = datos.reduce((suma, f) => suma + f.fuera_de_sede, 0)

  return (
    <>
      <div className="encabezado">
        <div>
          <h1>Disponibilidad</h1>
          <p>Ejemplares por libro y sede propietaria. Disponible = en su sede, sin préstamo ni reserva y con la sede activa.</p>
        </div>
      </div>

      <div className="grilla grilla-4">
        <Indicador etiqueta="Ejemplares en circulación" valor={total} />
        <Indicador etiqueta="Disponibles ahora" valor={disponibles} destacado />
        <Indicador etiqueta="Prestados" valor={prestados} />
        <Indicador etiqueta="Fuera de su sede" valor={fuera} detalle="En tránsito, en otra sede o por retornar" />
      </div>

      <section className="tarjeta separado">
        <div className="filtros">
          <div className="campo" style={{ flex: 1 }}>
            <label htmlFor="disp-libro">Libro</label>
            <select id="disp-libro" value={filtros.id_libro} onChange={cambiar('id_libro')}>
              <option value="">Todo el catálogo</option>
              {libros.datos.map((l) => <option key={l.id_libro} value={l.id_libro}>{l.titulo}</option>)}
            </select>
          </div>
          <div className="campo">
            <label htmlFor="disp-sede">Sede</label>
            <select id="disp-sede" value={filtros.id_sede} onChange={cambiar('id_sede')}>
              <option value="">Todas</option>
              {sedes.datos.map((s) => <option key={s.id_sede} value={s.id_sede}>{s.nombre}</option>)}
            </select>
          </div>
        </div>
        <Tabla cargando={filas.cargando} error={filas.error} filas={filas.datos}
          vacio="No hay ejemplares para el filtro elegido" columnas={[
            { titulo: 'Libro', render: (f) => <><span className="negrita">{f.titulo}</span><span className="secundario">ISBN {f.isbn}</span></> },
            { titulo: 'Sede', render: (f) => <>{f.sede}{f.estado_sede !== 'ACTIVA' && <> <Insignia valor="BAJA" texto="Sede de baja" /></>}</> },
            { titulo: 'Total', campo: 'total', clase: 'numero' },
            { titulo: 'Disponibles', clase: 'numero', render: (f) => <span className={f.disponibles ? 'texto-ok negrita' : 'texto-tenue'}>{f.disponibles}</span> },
            { titulo: '', render: (f) => <Barra valor={f.disponibles} maximo={f.total} /> },
            { titulo: 'Prestados', campo: 'prestados', clase: 'numero' },
            { titulo: 'Reservados', campo: 'reservados', clase: 'numero' },
            { titulo: 'Fuera de sede', campo: 'fuera_de_sede', clase: 'numero' },
            { titulo: 'No utilizables', campo: 'no_utilizables', clase: 'numero' },
          ]} />
      </section>
    </>
  )
}
