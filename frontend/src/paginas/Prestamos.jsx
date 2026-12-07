import { useState } from 'react'
import { Link } from 'react-router-dom'
import { post } from '../api'
import { useDatos, useOperacion } from '../hooks'
import { useSesion } from '../sesion'
import { etiqueta, fecha, fechaHora, opciones, pesos } from '../formato'
import Tabla from '../componentes/Tabla'
import Modal from '../componentes/Modal'
import { Campo, useFormulario } from '../componentes/Campo'
import { Alerta, BotonConfirmar, Datos, Insignia, Pestanas } from '../componentes/ui'

function NuevoPrestamo({ onCerrar, onGuardado }) {
  const { usuario } = useSesion()
  const socios = useDatos('/socios', {}, { inicial: [] })
  const libros = useDatos('/libros', {}, { inicial: [] })
  const sedes = useDatos('/sedes', { estado: 'ACTIVA' }, { inicial: [] })
  const { valores, cambiar } = useFormulario({ modo: 'directo', id_sede_destino: String(usuario.id_sede) })
  const ejemplares = useDatos('/ejemplares', { id_libro: valores.id_libro, estado: 'DISPONIBLE' },
    { inicial: [], activo: Boolean(valores.id_libro) })
  const reservas = useDatos('/reservas', { id_socio: valores.id_socio, estado: 'ASIGNADA' },
    { inicial: [], activo: Boolean(valores.id_socio) })
  const { ejecutar, procesando, error } = useOperacion()

  const candidatos = (valores.id_libro ? ejemplares.datos : [])
    .filter((e) => e.id_sede_actual === e.id_sede_propietaria)
  const elegido = candidatos.find((e) => String(e.id_ejemplar) === valores.id_ejemplar)
  const esLocal = elegido && String(elegido.id_sede_propietaria) === valores.id_sede_destino

  async function guardar(evento) {
    evento.preventDefault()
    const datos = { id_socio: Number(valores.id_socio) }
    if (valores.modo === 'reserva') {
      // QA-07: el destino es la sede de retiro que eligió el socio al reservar.
      datos.id_reserva = Number(valores.id_reserva)
    } else {
      datos.id_sede_destino = Number(valores.id_sede_destino)
      datos.id_ejemplar = Number(valores.id_ejemplar)
      datos.entregar_ahora = Boolean(esLocal && valores.entregar_ahora)
    }
    const prestamo = await ejecutar(() => post('/prestamos', datos), 'Préstamo registrado')
    if (prestamo) onGuardado(prestamo)
  }

  return (
    <Modal titulo="Nuevo préstamo" onCerrar={onCerrar} ancho
      pie={<><button className="boton" onClick={onCerrar}>Cancelar</button>
        <button className="boton boton-primario" form="form-prestamo" disabled={procesando}>Registrar préstamo</button></>}>
      <Alerta error={error} />
      <form id="form-prestamo" className="formulario" onSubmit={guardar}>
        <Campo etiqueta="Socio" nombre="id_socio" tipo="select" valores={valores} cambiar={cambiar} obligatorio anchoCompleto
          opciones={socios.datos.map((s) => ({ valor: String(s.id_socio),
            texto: `${s.nro_socio} · ${s.apellido}, ${s.nombre}${s.estado !== 'HABILITADO' ? ` (${etiqueta(s.estado)})` : ''}` }))} />
        <Campo etiqueta="Origen del préstamo" nombre="modo" tipo="select" valores={valores} cambiar={cambiar} anchoCompleto vacio="—"
          opciones={[{ valor: 'directo', texto: 'Elegir un ejemplar disponible' }, { valor: 'reserva', texto: 'Desde una reserva asignada del socio' }]} />

        {valores.modo === 'reserva' ? (
          <Campo etiqueta="Reserva asignada" nombre="id_reserva" tipo="select" valores={valores} cambiar={cambiar} obligatorio anchoCompleto
            vacio={valores.id_socio ? (reservas.datos.length ? 'Seleccione…' : 'El socio no tiene reservas asignadas') : 'Elija primero el socio'}
            opciones={reservas.datos.map((r) => ({ valor: String(r.id_reserva), texto: `${r.titulo} · ejemplar ${r.codigo_inventario} · retiro en ${r.sede_retiro}` }))} />
        ) : (
          <>
            <Campo etiqueta="Libro" nombre="id_libro" tipo="select" valores={valores} cambiar={cambiar} obligatorio anchoCompleto
              opciones={libros.datos.map((l) => ({ valor: String(l.id_libro), texto: `${l.titulo} — ${l.autores_texto}` }))} />
            <Campo etiqueta="Ejemplar disponible" nombre="id_ejemplar" tipo="select" valores={valores} cambiar={cambiar} obligatorio
              vacio={!valores.id_libro ? 'Elija primero el libro' : candidatos.length ? 'Seleccione…' : 'No hay ejemplares disponibles en la red'}
              opciones={candidatos.map((e) => ({ valor: String(e.id_ejemplar), texto: `${e.codigo_inventario} · sede ${e.sede_propietaria}` }))}
              ayuda="Si no hay ejemplares, puede registrar una reserva." />
          </>
        )}
        {valores.modo !== 'reserva' && (
          <Campo etiqueta="Sede de retiro (destino)" nombre="id_sede_destino" tipo="select" valores={valores} cambiar={cambiar} obligatorio
            opciones={sedes.datos.map((s) => ({ valor: String(s.id_sede), texto: s.nombre }))} />
        )}

        {valores.modo !== 'reserva' && elegido && (
          <div className="ancho-completo">
            <Alerta tipo="info">
              {esLocal
                ? <>Préstamo <strong>local</strong>: el ejemplar está en la sede de retiro.</>
                : <>Préstamo <strong>interbibliotecario</strong>: el ejemplar viajará de {elegido.sede_propietaria} a la sede de retiro con un remito.</>}
            </Alerta>
            {esLocal && (
              <label className="casilla">
                <input type="checkbox" checked={Boolean(valores.entregar_ahora)} onChange={(e) => cambiar('entregar_ahora', e.target.checked)} />
                Entregar ahora al socio
              </label>
            )}
          </div>
        )}
      </form>
    </Modal>
  )
}

function FichaPrestamo({ id, onCerrar, onCambio }) {
  const { tieneRol, usuario } = useSesion()
  const opera = tieneRol('BIBLIOTECARIO')
  const { datos: prestamo, recargar } = useDatos(`/prestamos/${id}`)
  const [devolviendo, setDevolviendo] = useState(false)
  const devolucion = useFormulario({ estado_fisico_devuelto: 'BUENO', observaciones: '' })
  const { ejecutar, procesando, error } = useOperacion()
  if (!prestamo) return null

  const accion = async (ruta, mensaje, datos) => {
    if (!(await ejecutar(() => post(`/prestamos/${id}/${ruta}`, datos), mensaje))) return
    setDevolviendo(false)
    recargar()
    onCambio()
  }
  // QA-06: entrega la sede de retiro. QA-08: también se cancela uno listo para retirar.
  const enSedeDeRetiro = usuario.id_sede === prestamo.id_sede_destino
  const entregable = enSedeDeRetiro &&
    ((prestamo.tipo === 'LOCAL' && prestamo.estado === 'SOLICITADO') || prestamo.estado === 'LISTO_PARA_RETIRO')
  const cancelable = prestamo.estado === 'SOLICITADO' || prestamo.estado === 'LISTO_PARA_RETIRO'

  return (
    <Modal titulo={`Préstamo ${prestamo.nro_prestamo}`} onCerrar={onCerrar} ancho
      pie={opera && <>
        {cancelable && <BotonConfirmar texto="Cancelar préstamo" pregunta="¿Cancelar el préstamo? No se puede deshacer."
          confirmar="Sí, cancelar" disabled={procesando} onConfirmar={() => accion('cancelar', 'Préstamo cancelado')} />}
        {entregable && <button className="boton boton-primario" disabled={procesando}
          onClick={() => accion('entregar', 'Ejemplar entregado al socio')}>Entregar al socio</button>}
        {['ACTIVO', 'VENCIDO'].includes(prestamo.estado) && !devolviendo &&
          <button className="boton boton-primario" onClick={() => setDevolviendo(true)}>Registrar devolución</button>}
      </>}>
      <Alerta error={error} />
      <Datos items={[
        ['Estado', <Insignia valor={prestamo.estado} />],
        ['Tipo', etiqueta(prestamo.tipo)],
        ['Socio', `${prestamo.socio} (${prestamo.nro_socio})`],
        ['Libro', prestamo.titulo],
        ['Ejemplar', prestamo.codigo_inventario],
        ['Ruta', prestamo.tipo === 'LOCAL' ? prestamo.sede_origen : `${prestamo.sede_origen} → ${prestamo.sede_destino}`],
        ['Solicitado', fechaHora(prestamo.fecha_solicitud)],
        ['Entregado', fechaHora(prestamo.fecha_entrega_socio)],
        ['Vence', fecha(prestamo.fecha_vencimiento)],
      ]} />

      {prestamo.tipo === 'INTERBIBLIOTECARIO' && ['SOLICITADO', 'EN_PREPARACION', 'EN_TRANSITO'].includes(prestamo.estado) && (
        <div className="separado">
          <Alerta tipo="info">
            {prestamo.estado === 'SOLICITADO'
              ? `Pendiente de envío: la logística de ${prestamo.sede_origen} debe incluirlo en un remito hacia ${prestamo.sede_destino}.`
              : <>El ejemplar está en camino. Siga el recorrido en <Link to="/remitos">Remitos</Link>.</>}
          </Alerta>
        </div>
      )}

      {devolviendo && (
        <form className="tarjeta tarjeta-cuerpo separado" onSubmit={(e) => { e.preventDefault(); accion('devolucion', 'Devolución registrada', devolucion.valores) }}>
          <p className="negrita">Registrar devolución</p>
          <p className="texto-suave">Las multas se calculan según el atraso y el estado físico del material.</p>
          <div className="formulario separado">
            <Campo etiqueta="Estado físico del material" nombre="estado_fisico_devuelto" tipo="select" obligatorio
              valores={devolucion.valores} cambiar={devolucion.cambiar} opciones={opciones(['BUENO', 'REGULAR', 'DANIADO', 'DESTRUIDO'])} />
            <Campo etiqueta="Observaciones" nombre="observaciones" valores={devolucion.valores} cambiar={devolucion.cambiar} />
          </div>
          <div className="fila separado">
            <button type="button" className="boton" onClick={() => setDevolviendo(false)}>Cancelar</button>
            <button className="boton boton-primario" disabled={procesando}>Confirmar devolución</button>
          </div>
        </form>
      )}

      {prestamo.devolucion && (
        <div className="separado">
          <h3>Devolución</h3>
          <div className="separado">
            <Datos items={[
              ['Fecha', fechaHora(prestamo.devolucion.fecha_hora)],
              ['Sede', prestamo.devolucion.sede_recepcion],
              ['Estado físico', <Insignia valor={prestamo.devolucion.estado_fisico_devuelto} />],
              ['Días de atraso', prestamo.devolucion.dias_atraso],
              ['Observaciones', prestamo.devolucion.observaciones],
            ]} />
          </div>
        </div>
      )}
      {prestamo.multas.length > 0 && (
        <div className="separado">
          <h3>Multas</h3>
          <Tabla filas={prestamo.multas} clave="id_multa" columnas={[
            { titulo: 'Motivo', render: (m) => etiqueta(m.motivo) },
            { titulo: 'Monto', clase: 'numero', render: (m) => pesos(m.monto) },
            { titulo: 'Estado', render: (m) => <Insignia valor={m.estado} /> },
          ]} />
        </div>
      )}
    </Modal>
  )
}

const VISTAS = { abiertos: 'ABIERTOS', vencidos: 'VENCIDO', listos: 'LISTO_PARA_RETIRO', todos: '' }

export default function Prestamos() {
  const { tieneRol } = useSesion()
  const [vista, setVista] = useState('abiertos')
  const [filtros, setFiltros] = useState({ tipo: '', texto: '' })
  const prestamos = useDatos('/prestamos', { ...filtros, estado: VISTAS[vista] })
  const [nuevo, setNuevo] = useState(false)
  const [viendo, setViendo] = useState(null)

  return (
    <>
      <div className="encabezado">
        <div><h1>Préstamos</h1><p>Préstamos locales e interbibliotecarios de toda la red.</p></div>
        {tieneRol('BIBLIOTECARIO') && <button className="boton boton-primario" onClick={() => setNuevo(true)}>Nuevo préstamo</button>}
      </div>
      <Pestanas activa={vista} onCambiar={setVista} opciones={[
        ['abiertos', 'Abiertos'], ['listos', 'Listos para retirar'], ['vencidos', 'Vencidos'], ['todos', 'Todos']]} />
      <section className="tarjeta">
        <div className="filtros">
          <div className="campo" style={{ flex: 1 }}>
            <label htmlFor="buscar-prestamo">Buscar</label>
            <input id="buscar-prestamo" placeholder="Número, libro, apellido o número de socio" value={filtros.texto}
              onChange={(e) => setFiltros({ ...filtros, texto: e.target.value })} />
          </div>
          <div className="campo">
            <label htmlFor="tipo-prestamo">Tipo</label>
            <select id="tipo-prestamo" value={filtros.tipo} onChange={(e) => setFiltros({ ...filtros, tipo: e.target.value })}>
              <option value="">Todos</option><option value="LOCAL">Locales</option><option value="INTERBIBLIOTECARIO">Interbibliotecarios</option>
            </select>
          </div>
        </div>
        <Tabla cargando={prestamos.cargando} error={prestamos.error} filas={prestamos.datos} clave="id_prestamo"
          onFila={(p) => setViendo(p.id_prestamo)} columnas={[
            { titulo: 'Préstamo', render: (p) => <><span className="negrita">{p.nro_prestamo}</span><span className="secundario">{fechaHora(p.fecha_solicitud)}</span></> },
            { titulo: 'Socio', render: (p) => <>{p.socio}<span className="secundario">{p.nro_socio}</span></> },
            { titulo: 'Libro', render: (p) => <>{p.titulo}<span className="secundario">{p.codigo_inventario}</span></> },
            { titulo: 'Ruta', render: (p) => (p.tipo === 'LOCAL' ? <>{p.sede_origen}<span className="secundario">Local</span></>
              : <>{p.sede_origen} → {p.sede_destino}<span className="secundario">Interbibliotecario</span></>) },
            { titulo: 'Vence', render: (p) => fecha(p.fecha_vencimiento) },
            { titulo: 'Estado', render: (p) => <Insignia valor={p.estado} /> },
          ]} />
      </section>
      {nuevo && <NuevoPrestamo onCerrar={() => setNuevo(false)}
        onGuardado={(p) => { setNuevo(false); prestamos.recargar(); setViendo(p.id_prestamo) }} />}
      {viendo && <FichaPrestamo id={viendo} onCerrar={() => setViendo(null)} onCambio={prestamos.recargar} />}
    </>
  )
}
