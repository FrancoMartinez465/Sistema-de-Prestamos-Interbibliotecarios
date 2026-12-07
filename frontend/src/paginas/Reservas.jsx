import { useState } from 'react'
import { post } from '../api'
import { useAvisos } from '../avisos'
import { useDatos, useOperacion } from '../hooks'
import { useSesion } from '../sesion'
import { fechaHora } from '../formato'
import Tabla from '../componentes/Tabla'
import Modal from '../componentes/Modal'
import { Campo, useFormulario } from '../componentes/Campo'
import { Alerta, BotonConfirmar, Insignia, Pestanas } from '../componentes/ui'

function NuevaReserva({ onCerrar, onGuardado }) {
  const { usuario } = useSesion()
  const avisar = useAvisos()
  const socios = useDatos('/socios', {}, { inicial: [] })
  const libros = useDatos('/libros', {}, { inicial: [] })
  const sedes = useDatos('/sedes', { estado: 'ACTIVA' }, { inicial: [] })
  const { valores, cambiar } = useFormulario({ id_sede_retiro: String(usuario.id_sede) })
  const { ejecutar, procesando, error } = useOperacion()

  async function guardar(evento) {
    evento.preventDefault()
    const reserva = await ejecutar(() => post('/reservas', {
      id_socio: Number(valores.id_socio), id_libro: Number(valores.id_libro), id_sede_retiro: Number(valores.id_sede_retiro),
    }))
    if (!reserva) return
    avisar(reserva.estado === 'ASIGNADA'
      ? `Reserva asignada: ejemplar ${reserva.codigo_inventario}. Se notificó al socio.`
      : 'No hay ejemplares disponibles: la reserva quedó en la cola de espera.')
    onGuardado()
  }

  return (
    <Modal titulo="Nueva reserva" onCerrar={onCerrar}
      pie={<><button className="boton" onClick={onCerrar}>Cancelar</button>
        <button className="boton boton-primario" form="form-reserva" disabled={procesando}>Reservar</button></>}>
      <Alerta error={error} />
      <p className="texto-suave" style={{ marginBottom: 14 }}>
        Se reserva el libro, no un ejemplar: si hay uno disponible en la red se asigna en el momento; si no, el socio queda en la cola de espera.
      </p>
      <form id="form-reserva" className="formulario" onSubmit={guardar}>
        <Campo etiqueta="Socio" nombre="id_socio" tipo="select" valores={valores} cambiar={cambiar} obligatorio anchoCompleto
          opciones={socios.datos.map((s) => ({ valor: String(s.id_socio), texto: `${s.nro_socio} · ${s.apellido}, ${s.nombre}` }))} />
        <Campo etiqueta="Libro" nombre="id_libro" tipo="select" valores={valores} cambiar={cambiar} obligatorio anchoCompleto
          opciones={libros.datos.map((l) => ({ valor: String(l.id_libro), texto: l.titulo }))} />
        <Campo etiqueta="Sede de retiro" nombre="id_sede_retiro" tipo="select" valores={valores} cambiar={cambiar} obligatorio
          opciones={sedes.datos.map((s) => ({ valor: String(s.id_sede), texto: s.nombre }))} />
      </form>
    </Modal>
  )
}

const VISTAS = { espera: 'PENDIENTE', asignadas: 'ASIGNADA', todas: '' }

export default function Reservas() {
  const { tieneRol } = useSesion()
  const opera = tieneRol('BIBLIOTECARIO')
  const [vista, setVista] = useState('espera')
  const reservas = useDatos('/reservas', { estado: VISTAS[vista] })
  const [nueva, setNueva] = useState(false)
  const { ejecutar, procesando } = useOperacion()
  const avisar = useAvisos()

  const prestar = async (reserva) => {
    const prestamo = await ejecutar(() => post('/prestamos', { id_socio: reserva.id_socio, id_reserva: reserva.id_reserva }))
    if (!prestamo) return
    reservas.recargar()
    avisar(`Préstamo ${prestamo.nro_prestamo} registrado (${prestamo.tipo === 'LOCAL' ? 'local' : 'interbibliotecario'})`)
  }
  const cancelar = async (reserva) => {
    if (await ejecutar(() => post(`/reservas/${reserva.id_reserva}/cancelar`), 'Reserva cancelada')) reservas.recargar()
  }

  return (
    <>
      <div className="encabezado">
        <div><h1>Reservas</h1><p>Cola de espera por libro. El primer ejemplar que se libera se asigna a la reserva más antigua.</p></div>
        {opera && <button className="boton boton-primario" onClick={() => setNueva(true)}>Nueva reserva</button>}
      </div>
      <Pestanas activa={vista} onCambiar={setVista} opciones={[['espera', 'En espera'], ['asignadas', 'Asignadas'], ['todas', 'Todas']]} />
      <section className="tarjeta">
        <Tabla cargando={reservas.cargando} error={reservas.error} filas={reservas.datos} clave="id_reserva"
          vacio="No hay reservas en este estado" columnas={[
            { titulo: 'Socio', render: (r) => <>{r.socio}<span className="secundario">{r.nro_socio}</span></> },
            { titulo: 'Libro', campo: 'titulo' },
            { titulo: 'Retiro en', campo: 'sede_retiro' },
            { titulo: 'Reservado', render: (r) => fechaHora(r.fecha_reserva) },
            { titulo: 'Ejemplar', render: (r) => (r.codigo_inventario
              ? <>{r.codigo_inventario}<span className="secundario">Retirar antes del {fechaHora(r.fecha_expiracion)}</span></> : '—') },
            { titulo: 'Estado', render: (r) => <Insignia valor={r.estado} /> },
            { titulo: '', clase: 'numero', render: (r) => opera && ['PENDIENTE', 'ASIGNADA'].includes(r.estado) && (
              <div className="fila-acciones">
                {r.estado === 'ASIGNADA' && <button className="boton boton-chico boton-primario" disabled={procesando} onClick={() => prestar(r)}>Prestar</button>}
                <BotonConfirmar chico texto="Cancelar" pregunta="¿Cancelar la reserva?" confirmar="Sí, cancelar"
                  disabled={procesando} onConfirmar={() => cancelar(r)} />
              </div>) },
          ]} />
      </section>
      {nueva && <NuevaReserva onCerrar={() => setNueva(false)} onGuardado={() => { setNueva(false); reservas.recargar() }} />}
    </>
  )
}
