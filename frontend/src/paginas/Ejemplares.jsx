import { useState } from 'react'
import { post } from '../api'
import { useDatos, useOperacion } from '../hooks'
import { useSesion } from '../sesion'
import { etiqueta, fecha, fechaHora, opciones } from '../formato'
import Tabla from '../componentes/Tabla'
import Modal from '../componentes/Modal'
import { Campo, cuerpo, useFormulario } from '../componentes/Campo'
import { Alerta, Datos, Insignia } from '../componentes/ui'

const ESTADOS = ['DISPONIBLE', 'RESERVADO', 'EN_TRANSITO', 'EN_SEDE_DESTINO', 'PRESTADO', 'PENDIENTE_RETORNO',
  'EN_TRANSITO_RETORNO', 'EN_REPARACION', 'EXTRAVIADO', 'BAJA']

// Cambios manuales que admite el backend según el estado actual.
const CAMBIOS = {
  DISPONIBLE: [['EN_REPARACION', 'Enviar a reparación'], ['BAJA', 'Dar de baja']],
  EN_REPARACION: [['DISPONIBLE', 'Reparado: volver a circulación'], ['BAJA', 'Dar de baja']],
  EXTRAVIADO: [['DISPONIBLE', 'Apareció: volver a circulación'], ['BAJA', 'Dar de baja']],
}

function NuevoEjemplar({ onCerrar, onGuardado }) {
  const { usuario } = useSesion()
  const libros = useDatos('/libros', {}, { inicial: [] })
  const sedes = useDatos('/sedes', { estado: 'ACTIVA' }, { inicial: [] })
  const { valores, cambiar } = useFormulario({ id_sede_propietaria: String(usuario.id_sede), estado_fisico: 'BUENO' })
  const { ejecutar, procesando, error } = useOperacion()

  const guardar = async (evento) => {
    evento.preventDefault()
    const ok = await ejecutar(() => post('/ejemplares', cuerpo(valores, ['id_libro', 'id_sede_propietaria'])), 'Ejemplar dado de alta')
    if (ok) onGuardado()
  }

  return (
    <Modal titulo="Nuevo ejemplar" onCerrar={onCerrar}
      pie={<><button className="boton" onClick={onCerrar}>Cancelar</button>
        <button className="boton boton-primario" form="form-ejemplar" disabled={procesando}>Guardar</button></>}>
      <Alerta error={error} />
      <form id="form-ejemplar" className="formulario" onSubmit={guardar}>
        <Campo etiqueta="Libro" nombre="id_libro" tipo="select" valores={valores} cambiar={cambiar} obligatorio anchoCompleto
          opciones={libros.datos.map((l) => ({ valor: String(l.id_libro), texto: `${l.titulo} — ${l.autores_texto}` }))} />
        <Campo etiqueta="Código de inventario" nombre="codigo_inventario" valores={valores} cambiar={cambiar} obligatorio
          ayuda="Único en toda la red, por ejemplo CEN-001-3" />
        <Campo etiqueta="Sede propietaria" nombre="id_sede_propietaria" tipo="select" valores={valores} cambiar={cambiar} obligatorio
          opciones={sedes.datos.map((s) => ({ valor: String(s.id_sede), texto: s.nombre }))} />
        <Campo etiqueta="Estado físico" nombre="estado_fisico" tipo="select" valores={valores} cambiar={cambiar}
          opciones={opciones(['BUENO', 'REGULAR'])} />
      </form>
    </Modal>
  )
}

function FichaEjemplar({ id, onCerrar, onCambio }) {
  const { tieneRol } = useSesion()
  const { datos: ejemplar, recargar } = useDatos(`/ejemplares/${id}`)
  const [cambio, setCambio] = useState(null)
  const formulario = useFormulario({ estado_fisico: '', motivo: '' })
  const { ejecutar, procesando, error } = useOperacion()
  if (!ejemplar) return null

  const disponibles = tieneRol('ADMIN', 'BIBLIOTECARIO') ? (CAMBIOS[ejemplar.estado_circulacion] || []) : []
  const confirmar = async (evento) => {
    evento.preventDefault()
    const ok = await ejecutar(() => post(`/ejemplares/${id}/estado`, cuerpo({ estado: cambio, ...formulario.valores })),
      'Estado del ejemplar actualizado')
    if (!ok) return
    setCambio(null)
    recargar()
    onCambio()
  }

  return (
    <Modal titulo={`Ejemplar ${ejemplar.codigo_inventario}`} onCerrar={onCerrar} ancho>
      <Alerta error={error} />
      <Datos items={[
        ['Libro', ejemplar.titulo],
        ['Estado', <Insignia valor={ejemplar.estado_circulacion} />],
        ['Estado físico', <Insignia valor={ejemplar.estado_fisico} />],
        ['Sede propietaria', ejemplar.sede_propietaria],
        ['Ubicación actual', ejemplar.sede_actual],
        ['Ingreso', fecha(ejemplar.fecha_ingreso)],
        ejemplar.fecha_baja && ['Baja', fecha(ejemplar.fecha_baja)],
      ]} />

      {disponibles.length > 0 && !cambio && (
        <div className="fila separado">
          {disponibles.map(([estado, texto]) => (
            <button key={estado} className={`boton ${estado === 'BAJA' ? 'boton-peligro' : ''}`} onClick={() => setCambio(estado)}>{texto}</button>
          ))}
        </div>
      )}
      {cambio && (
        <form className="tarjeta tarjeta-cuerpo separado" onSubmit={confirmar}>
          <p className="negrita">Pasar a {etiqueta(cambio).toLowerCase()}</p>
          <div className="formulario separado">
            <Campo etiqueta="Estado físico" nombre="estado_fisico" tipo="select" valores={formulario.valores} cambiar={formulario.cambiar}
              opciones={opciones(cambio === 'BAJA' ? ['BUENO', 'REGULAR', 'DANIADO', 'DESTRUIDO'] : ['BUENO', 'REGULAR', 'DANIADO'])}
              vacio="Sin cambios" />
            <Campo etiqueta="Motivo" nombre="motivo" valores={formulario.valores} cambiar={formulario.cambiar} />
          </div>
          <div className="fila separado">
            <button type="button" className="boton" onClick={() => setCambio(null)}>Cancelar</button>
            <button className="boton boton-primario" disabled={procesando}>Confirmar</button>
          </div>
        </form>
      )}

      <h3 className="separado">Historial de estados</h3>
      <ol className="linea-tiempo separado">
        {ejemplar.historial.map((h) => (
          <li key={h.id_historial}>
            <div className="fila"><Insignia valor={h.estado_nuevo} /><span className="momento">{fechaHora(h.fecha_hora)} · {h.sede}{h.empleado ? ` · ${h.empleado}` : ' · proceso automático'}</span></div>
            {h.motivo && <div className="observacion">{h.motivo}</div>}
          </li>
        ))}
      </ol>
    </Modal>
  )
}

export default function Ejemplares() {
  const { tieneRol } = useSesion()
  const [filtros, setFiltros] = useState({ texto: '', id_sede: '', estado: '' })
  const ejemplares = useDatos('/ejemplares', filtros)
  const sedes = useDatos('/sedes', {}, { inicial: [] })
  const [nuevo, setNuevo] = useState(false)
  const [viendo, setViendo] = useState(null)
  const cambiar = (clave) => (e) => setFiltros({ ...filtros, [clave]: e.target.value })

  return (
    <>
      <div className="encabezado">
        <div><h1>Ejemplares</h1><p>Copias físicas de cada libro, con su sede propietaria y su ubicación actual.</p></div>
        {tieneRol('ADMIN', 'BIBLIOTECARIO') && <button className="boton boton-primario" onClick={() => setNuevo(true)}>Nuevo ejemplar</button>}
      </div>
      <section className="tarjeta">
        <div className="filtros">
          <div className="campo" style={{ flex: 1 }}>
            <label htmlFor="buscar-ejemplar">Buscar</label>
            <input id="buscar-ejemplar" placeholder="Código de inventario o título" value={filtros.texto} onChange={cambiar('texto')} />
          </div>
          <div className="campo">
            <label htmlFor="sede-ejemplar">Sede</label>
            <select id="sede-ejemplar" value={filtros.id_sede} onChange={cambiar('id_sede')}>
              <option value="">Todas</option>
              {sedes.datos.map((s) => <option key={s.id_sede} value={s.id_sede}>{s.nombre}</option>)}
            </select>
          </div>
          <div className="campo">
            <label htmlFor="estado-ejemplar">Estado</label>
            <select id="estado-ejemplar" value={filtros.estado} onChange={cambiar('estado')}>
              <option value="">Todos</option>
              {opciones(ESTADOS).map((o) => <option key={o.valor} value={o.valor}>{o.texto}</option>)}
            </select>
          </div>
        </div>
        <Tabla cargando={ejemplares.cargando} error={ejemplares.error} filas={ejemplares.datos} clave="id_ejemplar"
          onFila={(e) => setViendo(e.id_ejemplar)} columnas={[
            { titulo: 'Código', render: (e) => <code>{e.codigo_inventario}</code> },
            { titulo: 'Libro', campo: 'titulo' },
            { titulo: 'Propietaria', campo: 'sede_propietaria' },
            { titulo: 'Ubicación', render: (e) => (e.sede_actual === e.sede_propietaria ? e.sede_actual : <span className="negrita">{e.sede_actual}</span>) },
            { titulo: 'Estado', render: (e) => <Insignia valor={e.estado_circulacion} /> },
            { titulo: 'Físico', render: (e) => etiqueta(e.estado_fisico) },
          ]} />
      </section>
      {nuevo && <NuevoEjemplar onCerrar={() => setNuevo(false)} onGuardado={() => { setNuevo(false); ejemplares.recargar() }} />}
      {viendo && <FichaEjemplar id={viendo} onCerrar={() => setViendo(null)} onCambio={ejemplares.recargar} />}
    </>
  )
}
