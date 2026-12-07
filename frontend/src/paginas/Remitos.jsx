import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { post } from '../api'
import { useDatos, useOperacion } from '../hooks'
import { useSesion } from '../sesion'
import { etiqueta, fechaHora } from '../formato'
import Tabla from '../componentes/Tabla'
import Modal from '../componentes/Modal'
import { Campo, useFormulario } from '../componentes/Campo'
import { Alerta, Insignia, Pestanas } from '../componentes/ui'

function NuevoRemito({ onCerrar }) {
  const { usuario } = useSesion()
  const navegar = useNavigate()
  const sedes = useDatos('/sedes', { estado: 'ACTIVA' }, { inicial: [] })
  const solicitados = useDatos('/prestamos', { estado: 'SOLICITADO', tipo: 'INTERBIBLIOTECARIO' }, { inicial: [] })
  const pendientes = useDatos('/ejemplares', { estado: 'PENDIENTE_RETORNO' }, { inicial: [] })
  const { valores, cambiar, setValores } = useFormulario({ tipo: 'ENVIO', id_sede_destino: '', items: [], transportista: '' })
  const { ejecutar, procesando, error } = useOperacion()

  const destino = Number(valores.id_sede_destino)
  const envio = valores.tipo === 'ENVIO'
  const candidatos = envio
    ? solicitados.datos.filter((p) => p.id_sede_origen === usuario.id_sede && p.id_sede_destino === destino)
      .map((p) => ({ valor: String(p.id_prestamo), texto: `${p.nro_prestamo} · ${p.titulo} (${p.codigo_inventario}) · ${p.socio}` }))
    : pendientes.datos.filter((e) => e.id_sede_actual === usuario.id_sede && e.id_sede_propietaria === destino)
      .map((e) => ({ valor: String(e.id_ejemplar), texto: `${e.codigo_inventario} · ${e.titulo}${e.estado_fisico === 'DANIADO' ? ' (dañado)' : ''}` }))

  // Cantidad pendiente por sede destino, para orientar al usuario.
  const pendientesPorSede = (idSede) => (envio
    ? solicitados.datos.filter((p) => p.id_sede_origen === usuario.id_sede && p.id_sede_destino === idSede).length
    : pendientes.datos.filter((e) => e.id_sede_actual === usuario.id_sede && e.id_sede_propietaria === idSede).length)

  async function guardar(evento) {
    evento.preventDefault()
    const datos = { tipo: valores.tipo, id_sede_destino: destino, transportista: valores.transportista || undefined,
      [envio ? 'prestamos' : 'ejemplares']: valores.items.map(Number) }
    const remito = await ejecutar(() => post('/remitos', datos), 'Remito generado')
    if (remito) navegar(`/remitos/${remito.id_remito}`)
  }

  return (
    <Modal titulo={`Nuevo remito desde ${usuario.sede}`} onCerrar={onCerrar} ancho
      pie={<><button className="boton" onClick={onCerrar}>Cancelar</button>
        <button className="boton boton-primario" form="form-remito" disabled={procesando || valores.items.length === 0}>Generar remito</button></>}>
      <Alerta error={error} />
      <form id="form-remito" className="formulario" onSubmit={guardar}>
        <Campo etiqueta="Tipo" nombre="tipo" tipo="select" valores={valores} vacio="—"
          cambiar={(n, v) => setValores({ ...valores, tipo: v, items: [] })}
          opciones={[{ valor: 'ENVIO', texto: 'Envío de préstamos interbibliotecarios' }, { valor: 'RETORNO', texto: 'Retorno de ejemplares a su sede' }]} />
        <Campo etiqueta="Sede de destino" nombre="id_sede_destino" tipo="select" valores={valores} obligatorio
          cambiar={(n, v) => setValores({ ...valores, id_sede_destino: v, items: [] })}
          opciones={sedes.datos.filter((s) => s.id_sede !== usuario.id_sede)
            .map((s) => ({ valor: String(s.id_sede), texto: `${s.nombre} (${pendientesPorSede(s.id_sede)} pendiente/s)` }))} />
        {valores.id_sede_destino && (candidatos.length > 0 ? (
          <Campo etiqueta={envio ? 'Préstamos a enviar' : 'Ejemplares a retornar'} nombre="items" tipo="casillas"
            valores={valores} cambiar={cambiar} opciones={candidatos} anchoCompleto obligatorio />
        ) : (
          <div className="ancho-completo">
            <Alerta tipo="info">
              {envio ? 'No hay préstamos solicitados para enviar a esa sede.' : 'No hay ejemplares de esa sede pendientes de retorno aquí.'}
            </Alerta>
          </div>
        ))}
        <Campo etiqueta="Transportista" nombre="transportista" valores={valores} cambiar={cambiar} anchoCompleto />
      </form>
    </Modal>
  )
}

const VISTAS = { curso: 'ABIERTOS', conformes: 'RECIBIDO_CONFORME', incidencias: 'RECIBIDO_CON_INCIDENCIAS', todos: '' }

export default function Remitos() {
  const { tieneRol, usuario } = useSesion()
  const navegar = useNavigate()
  const [vista, setVista] = useState('curso')
  const [tipo, setTipo] = useState('')
  const [soloMiSede, setSoloMiSede] = useState(tieneRol('LOGISTICA'))
  const remitos = useDatos('/remitos', { estado: VISTAS[vista], tipo, id_sede: soloMiSede ? usuario.id_sede : '' })
  const [nuevo, setNuevo] = useState(false)

  return (
    <>
      <div className="encabezado">
        <div><h1>Remitos</h1><p>Paquetes entre sedes. Cada cambio de estado queda registrado con fecha, sede y responsable.</p></div>
        {tieneRol('LOGISTICA') && <button className="boton boton-primario" onClick={() => setNuevo(true)}>Nuevo remito</button>}
      </div>
      <Pestanas activa={vista} onCambiar={setVista} opciones={[
        ['curso', 'En curso'], ['conformes', 'Recibidos conformes'], ['incidencias', 'Con incidencias'], ['todos', 'Todos']]} />
      <section className="tarjeta">
        <div className="filtros">
          <div className="campo">
            <label htmlFor="tipo-remito">Tipo</label>
            <select id="tipo-remito" value={tipo} onChange={(e) => setTipo(e.target.value)}>
              <option value="">Todos</option><option value="ENVIO">Envíos</option><option value="RETORNO">Retornos</option>
            </select>
          </div>
          <label className="casilla">
            <input type="checkbox" checked={soloMiSede} onChange={(e) => setSoloMiSede(e.target.checked)} />
            Solo los que pasan por {usuario.sede}
          </label>
        </div>
        <Tabla cargando={remitos.cargando} error={remitos.error} filas={remitos.datos} clave="id_remito"
          onFila={(r) => navegar(`/remitos/${r.id_remito}`)} vacio="No hay remitos para mostrar" columnas={[
            { titulo: 'Remito', render: (r) => <><span className="negrita">{r.nro_remito}</span><span className="secundario">{etiqueta(r.tipo)}</span></> },
            { titulo: 'Ruta', render: (r) => `${r.sede_origen} → ${r.sede_destino}` },
            { titulo: 'Ejemplares', campo: 'cantidad_ejemplares', clase: 'numero' },
            { titulo: 'Emitido', render: (r) => fechaHora(r.fecha_emision) },
            { titulo: 'Despachado', render: (r) => fechaHora(r.fecha_despacho) },
            { titulo: 'Estado', render: (r) => <Insignia valor={r.estado_actual} /> },
          ]} />
      </section>
      {nuevo && <NuevoRemito onCerrar={() => setNuevo(false)} />}
    </>
  )
}
