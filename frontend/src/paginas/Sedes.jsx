import { useState } from 'react'
import { del, post, put } from '../api'
import { useDatos, useOperacion } from '../hooks'
import { useSesion } from '../sesion'
import { etiqueta, fecha, opciones } from '../formato'
import Tabla from '../componentes/Tabla'
import Modal from '../componentes/Modal'
import { Campo, cuerpo, useFormulario } from '../componentes/Campo'
import { Alerta, Datos, Insignia } from '../componentes/ui'

const DIAS = ['LUN', 'MAR', 'MIE', 'JUE', 'VIE', 'SAB', 'DOM']
const VACIA = { nombre: '', calle: '', numero: '', localidad: '', provincia: 'Córdoba', codigo_postal: '', telefono: '', email: '' }

function FormularioSede({ sede, onCerrar, onGuardado }) {
  const { valores, cambiar } = useFormulario(sede ? { ...VACIA, ...sede } : VACIA)
  const { ejecutar, procesando, error } = useOperacion()

  async function guardar(evento) {
    evento.preventDefault()
    const campos = Object.keys(VACIA).reduce((acc, clave) => ({ ...acc, [clave]: valores[clave] }), {})
    const ok = await ejecutar(() => (sede ? put(`/sedes/${sede.id_sede}`, cuerpo(campos)) : post('/sedes', cuerpo(campos))),
      sede ? 'Sede actualizada' : 'Sede creada')
    if (ok) onGuardado()
  }

  return (
    <Modal titulo={sede ? `Editar sede ${sede.nombre}` : 'Nueva sede'} onCerrar={onCerrar}
      pie={<><button className="boton" onClick={onCerrar}>Cancelar</button>
        <button className="boton boton-primario" form="form-sede" disabled={procesando}>Guardar</button></>}>
      <Alerta error={error} />
      <form id="form-sede" className="formulario" onSubmit={guardar}>
        <Campo etiqueta="Nombre" nombre="nombre" valores={valores} cambiar={cambiar} obligatorio anchoCompleto />
        <Campo etiqueta="Calle" nombre="calle" valores={valores} cambiar={cambiar} obligatorio />
        <Campo etiqueta="Número" nombre="numero" valores={valores} cambiar={cambiar} obligatorio />
        <Campo etiqueta="Localidad" nombre="localidad" valores={valores} cambiar={cambiar} obligatorio />
        <Campo etiqueta="Provincia" nombre="provincia" valores={valores} cambiar={cambiar} obligatorio />
        <Campo etiqueta="Código postal" nombre="codigo_postal" valores={valores} cambiar={cambiar} />
        <Campo etiqueta="Teléfono" nombre="telefono" valores={valores} cambiar={cambiar} obligatorio />
        <Campo etiqueta="Email" nombre="email" tipo="email" valores={valores} cambiar={cambiar} obligatorio anchoCompleto />
      </form>
    </Modal>
  )
}

function FichaSede({ id, onCerrar, onCambio }) {
  const { tieneRol } = useSesion()
  const esAdmin = tieneRol('ADMIN')
  const { datos: sede, recargar } = useDatos(`/sedes/${id}`)
  const horario = useFormulario({ dia_semana: 'LUN', hora_apertura: '08:00', hora_cierre: '20:00' })
  const baja = useFormulario({ motivo: '' })
  const { ejecutar, procesando, error } = useOperacion()
  const [confirmarBaja, setConfirmarBaja] = useState(false)

  if (!sede) return null
  const activa = sede.estado === 'ACTIVA'

  const agregarHorario = async (evento) => {
    evento.preventDefault()
    if (await ejecutar(() => post(`/sedes/${id}/horarios`, horario.valores), 'Horario agregado')) recargar()
  }
  const quitarHorario = async (idHorario) => {
    if (await ejecutar(() => del(`/sedes/${id}/horarios/${idHorario}`), 'Horario eliminado')) recargar()
  }
  const darDeBaja = async (evento) => {
    evento.preventDefault()
    if (!(await ejecutar(() => post(`/sedes/${id}/baja`, baja.valores), 'Sede dada de baja'))) return
    setConfirmarBaja(false)
    recargar()
    onCambio()
  }

  return (
    <Modal titulo={`Sede ${sede.nombre}`} onCerrar={onCerrar} ancho>
      <Alerta error={error} />
      <Datos items={[
        ['Estado', <Insignia valor={sede.estado} />],
        ['Dirección', `${sede.calle} ${sede.numero}, ${sede.localidad}`],
        ['Provincia', sede.provincia],
        ['Teléfono', sede.telefono],
        ['Email', sede.email],
        ['Alta', fecha(sede.fecha_alta)],
        sede.fecha_baja && ['Baja', `${fecha(sede.fecha_baja)} — ${sede.motivo_baja}`],
      ]} />

      <h3 className="separado">Horarios de atención</h3>
      <Tabla filas={sede.horarios} clave="id_horario" vacio="Sin horarios cargados" columnas={[
        { titulo: 'Día', render: (h) => etiqueta(h.dia_semana) },
        { titulo: 'Apertura', campo: 'hora_apertura' },
        { titulo: 'Cierre', campo: 'hora_cierre' },
        ...(esAdmin ? [{ titulo: '', clase: 'numero', render: (h) => (
          <button className="boton boton-chico boton-peligro" onClick={() => quitarHorario(h.id_horario)}>Quitar</button>) }] : []),
      ]} />

      {esAdmin && activa && (
        <form className="fila separado" onSubmit={agregarHorario}>
          <select value={horario.valores.dia_semana} onChange={(e) => horario.cambiar('dia_semana', e.target.value)} style={{ width: 140 }}>
            {opciones(DIAS).map((o) => <option key={o.valor} value={o.valor}>{o.texto}</option>)}
          </select>
          <input type="time" value={horario.valores.hora_apertura} onChange={(e) => horario.cambiar('hora_apertura', e.target.value)} style={{ width: 130 }} />
          <input type="time" value={horario.valores.hora_cierre} onChange={(e) => horario.cambiar('hora_cierre', e.target.value)} style={{ width: 130 }} />
          <button className="boton" disabled={procesando}>Agregar horario</button>
        </form>
      )}

      {esAdmin && activa && (
        <div className="separado">
          {!confirmarBaja ? (
            <button className="boton boton-peligro" onClick={() => setConfirmarBaja(true)}>Dar de baja la sede</button>
          ) : (
            <form className="tarjeta tarjeta-cuerpo" onSubmit={darDeBaja}>
              <p className="negrita">Dar de baja la sede {sede.nombre}</p>
              <p className="texto-suave">No se podrán iniciar préstamos, reservas ni envíos hacia o desde esta sede.</p>
              <div className="separado"><Campo etiqueta="Motivo" nombre="motivo" valores={baja.valores} cambiar={baja.cambiar} obligatorio /></div>
              <div className="fila separado">
                <button type="button" className="boton" onClick={() => setConfirmarBaja(false)}>Cancelar</button>
                <button className="boton boton-peligro" disabled={procesando}>Confirmar baja</button>
              </div>
            </form>
          )}
        </div>
      )}
    </Modal>
  )
}

export default function Sedes() {
  const { tieneRol } = useSesion()
  const [estado, setEstado] = useState('')
  const sedes = useDatos('/sedes', { estado })
  const [editando, setEditando] = useState(null)
  const [viendo, setViendo] = useState(null)

  return (
    <>
      <div className="encabezado">
        <div><h1>Sedes</h1><p>Sedes de la red, con su dirección, contacto, horarios y estado.</p></div>
        {tieneRol('ADMIN') && <button className="boton boton-primario" onClick={() => setEditando({})}>Nueva sede</button>}
      </div>
      <section className="tarjeta">
        <div className="filtros">
          <div className="campo">
            <label htmlFor="filtro-estado">Estado</label>
            <select id="filtro-estado" value={estado} onChange={(e) => setEstado(e.target.value)}>
              <option value="">Todas</option><option value="ACTIVA">Activas</option><option value="BAJA">Dadas de baja</option>
            </select>
          </div>
        </div>
        <Tabla cargando={sedes.cargando} error={sedes.error} filas={sedes.datos} clave="id_sede" columnas={[
          { titulo: 'Sede', render: (s) => <><span className="negrita">{s.nombre}</span><span className="secundario">{s.email}</span></> },
          { titulo: 'Dirección', render: (s) => `${s.calle} ${s.numero}, ${s.localidad}` },
          { titulo: 'Teléfono', campo: 'telefono' },
          { titulo: 'Estado', render: (s) => <Insignia valor={s.estado} /> },
          { titulo: '', clase: 'numero', render: (s) => (
            <div className="fila-acciones">
              <button className="boton boton-chico" onClick={() => setViendo(s.id_sede)}>Ver</button>
              {tieneRol('ADMIN') && s.estado === 'ACTIVA' && (
                <button className="boton boton-chico" onClick={() => setEditando(s)}>Editar</button>)}
            </div>) },
        ]} />
      </section>
      {editando && <FormularioSede sede={editando.id_sede ? editando : null} onCerrar={() => setEditando(null)}
        onGuardado={() => { setEditando(null); sedes.recargar() }} />}
      {viendo && <FichaSede id={viendo} onCerrar={() => setViendo(null)} onCambio={sedes.recargar} />}
    </>
  )
}
