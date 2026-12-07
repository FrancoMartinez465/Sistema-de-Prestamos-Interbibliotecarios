import { useState } from 'react'
import { post, put } from '../api'
import { useDatos, useOperacion } from '../hooks'
import { useSesion } from '../sesion'
import { etiqueta, fecha, opciones, pesos } from '../formato'
import Tabla from '../componentes/Tabla'
import Modal from '../componentes/Modal'
import { Campo, cuerpo, useFormulario } from '../componentes/Campo'
import { Alerta, Datos, Insignia, Pestanas } from '../componentes/ui'

const TIPOS_DOC = opciones(['DNI', 'PAS', 'LC', 'LE'])
const MOTIVOS = opciones(['ADMINISTRATIVO', 'ATRASO', 'DANIO', 'EXTRAVIO', 'MULTA_IMPAGA'])
const CAMPOS = ['tipo_documento', 'nro_documento', 'nombre', 'apellido', 'email', 'telefono', 'domicilio',
  'fecha_nacimiento', 'id_sede_alta']

function FormularioSocio({ socio, sedes, onCerrar, onGuardado }) {
  const { usuario } = useSesion()
  const inicial = socio
    ? CAMPOS.reduce((acc, c) => ({ ...acc, [c]: socio[c] == null ? '' : String(socio[c]) }), {})
    : { tipo_documento: 'DNI', id_sede_alta: String(usuario.id_sede) }
  const { valores, cambiar } = useFormulario(inicial)
  const { ejecutar, procesando, error } = useOperacion()

  async function guardar(evento) {
    evento.preventDefault()
    const datos = cuerpo(valores, ['id_sede_alta'])
    const resultado = await ejecutar(() => (socio ? put(`/socios/${socio.id_socio}`, datos) : post('/socios', datos)),
      socio ? 'Socio actualizado' : 'Socio dado de alta')
    if (resultado) onGuardado(resultado)
  }

  return (
    <Modal titulo={socio ? `Editar socio ${socio.nro_socio}` : 'Nuevo socio'} onCerrar={onCerrar}
      pie={<><button className="boton" onClick={onCerrar}>Cancelar</button>
        <button className="boton boton-primario" form="form-socio" disabled={procesando}>Guardar</button></>}>
      <Alerta error={error} />
      <form id="form-socio" className="formulario" onSubmit={guardar}>
        <Campo etiqueta="Tipo de documento" nombre="tipo_documento" tipo="select" opciones={TIPOS_DOC} valores={valores} cambiar={cambiar} obligatorio />
        <Campo etiqueta="Número de documento" nombre="nro_documento" valores={valores} cambiar={cambiar} obligatorio />
        <Campo etiqueta="Nombre" nombre="nombre" valores={valores} cambiar={cambiar} obligatorio />
        <Campo etiqueta="Apellido" nombre="apellido" valores={valores} cambiar={cambiar} obligatorio />
        <Campo etiqueta="Email" nombre="email" tipo="email" valores={valores} cambiar={cambiar} obligatorio />
        <Campo etiqueta="Teléfono" nombre="telefono" valores={valores} cambiar={cambiar} />
        <Campo etiqueta="Domicilio" nombre="domicilio" valores={valores} cambiar={cambiar} />
        <Campo etiqueta="Fecha de nacimiento" nombre="fecha_nacimiento" tipo="date" valores={valores} cambiar={cambiar} />
        <Campo etiqueta="Sede de alta" nombre="id_sede_alta" tipo="select" valores={valores} cambiar={cambiar} obligatorio
          opciones={sedes.map((s) => ({ valor: String(s.id_sede), texto: s.nombre }))} />
      </form>
    </Modal>
  )
}

function FichaSocio({ id, onCerrar, onEditar, onCambio }) {
  const { tieneRol } = useSesion()
  const puedeEditar = tieneRol('ADMIN', 'BIBLIOTECARIO')
  const { datos: socio, recargar } = useDatos(`/socios/${id}`)
  const prestamos = useDatos('/prestamos', { id_socio: id })
  const lecturas = useDatos(`/socios/${id}/historial-lecturas`)
  const multas = useDatos('/multas', { id_socio: id })
  const [pestana, setPestana] = useState('prestamos')
  const sancion = useFormulario({ motivo: 'ADMINISTRATIVO', fecha_hasta: '', observaciones: '' })
  const [inhabilitando, setInhabilitando] = useState(false)
  const { ejecutar, procesando, error } = useOperacion()

  if (!socio) return null
  const actualizar = () => { recargar(); onCambio() }

  const inhabilitar = async (evento) => {
    evento.preventDefault()
    if (!(await ejecutar(() => post(`/socios/${id}/inhabilitaciones`, cuerpo(sancion.valores)), 'Socio inhabilitado'))) return
    setInhabilitando(false)
    actualizar()
  }
  const rehabilitar = async () => {
    if (await ejecutar(() => post(`/socios/${id}/rehabilitar`), 'Socio rehabilitado')) actualizar()
  }

  const vigente = socio.inhabilitacion_vigente
  return (
    <Modal titulo={`${socio.nombre} ${socio.apellido} · ${socio.nro_socio}`} onCerrar={onCerrar} ancho
      pie={puedeEditar && <>
        <button className="boton" onClick={() => onEditar(socio)}>Editar datos</button>
        {socio.puede_operar
          ? <button className="boton boton-peligro" onClick={() => setInhabilitando(true)}>Inhabilitar</button>
          : <button className="boton boton-primario" onClick={rehabilitar} disabled={procesando}>Rehabilitar</button>}
      </>}>
      <Alerta error={error} />
      {!socio.puede_operar && (
        <Alerta tipo="error" error={null}>
          No puede tomar préstamos ni reservar
          {vigente && <> — sanción por {etiqueta(vigente.motivo).toLowerCase()}{vigente.fecha_hasta ? ` hasta el ${fecha(vigente.fecha_hasta)}` : ' por tiempo indeterminado'}</>}.
        </Alerta>
      )}
      <Datos items={[
        ['Documento', `${socio.tipo_documento} ${socio.nro_documento}`],
        ['Email', socio.email],
        ['Teléfono', socio.telefono],
        ['Domicilio', socio.domicilio],
        ['Sede de alta', socio.sede_alta],
        ['Socio desde', fecha(socio.fecha_alta)],
        ['Estado', <Insignia valor={socio.puede_operar ? 'HABILITADO' : 'INHABILITADO'} />],
      ]} />

      {inhabilitando && (
        <form className="tarjeta tarjeta-cuerpo separado" onSubmit={inhabilitar}>
          <div className="formulario">
            <Campo etiqueta="Motivo" nombre="motivo" tipo="select" opciones={MOTIVOS} valores={sancion.valores} cambiar={sancion.cambiar} obligatorio />
            <Campo etiqueta="Hasta" nombre="fecha_hasta" tipo="date" valores={sancion.valores} cambiar={sancion.cambiar}
              ayuda="Vacío: por tiempo indeterminado" />
            <Campo etiqueta="Observaciones" nombre="observaciones" valores={sancion.valores} cambiar={sancion.cambiar} anchoCompleto />
          </div>
          <div className="fila separado">
            <button type="button" className="boton" onClick={() => setInhabilitando(false)}>Cancelar</button>
            <button className="boton boton-peligro" disabled={procesando}>Confirmar inhabilitación</button>
          </div>
        </form>
      )}

      <div className="separado">
        <Pestanas activa={pestana} onCambiar={setPestana} opciones={[
          ['prestamos', 'Préstamos'], ['lecturas', 'Historial de lecturas'], ['multas', 'Multas'], ['sanciones', 'Sanciones']]} />
        {pestana === 'prestamos' && <Tabla filas={prestamos.datos} cargando={prestamos.cargando} clave="id_prestamo" columnas={[
          { titulo: 'Préstamo', campo: 'nro_prestamo' },
          { titulo: 'Libro', campo: 'titulo' },
          { titulo: 'Tipo', render: (p) => etiqueta(p.tipo) },
          { titulo: 'Vence', render: (p) => fecha(p.fecha_vencimiento) },
          { titulo: 'Estado', render: (p) => <Insignia valor={p.estado} /> },
        ]} />}
        {pestana === 'lecturas' && <Tabla filas={lecturas.datos} cargando={lecturas.cargando} clave="id_prestamo"
          vacio="Todavía no devolvió ningún libro" columnas={[
            { titulo: 'Libro', render: (l) => <>{l.titulo}<span className="secundario">{l.autores}</span></> },
            { titulo: 'Retirado', render: (l) => fecha(l.fecha_entrega_socio) },
            { titulo: 'Devuelto', render: (l) => fecha(l.fecha_devolucion) },
          ]} />}
        {pestana === 'multas' && <Tabla filas={multas.datos} cargando={multas.cargando} clave="id_multa" columnas={[
          { titulo: 'Préstamo', campo: 'nro_prestamo' },
          { titulo: 'Motivo', render: (m) => etiqueta(m.motivo) },
          { titulo: 'Monto', clase: 'numero', render: (m) => pesos(m.monto) },
          { titulo: 'Estado', render: (m) => <Insignia valor={m.estado} /> },
        ]} />}
        {pestana === 'sanciones' && <Tabla filas={socio.inhabilitaciones} clave="id_inhabilitacion" vacio="Sin sanciones" columnas={[
          { titulo: 'Motivo', render: (i) => etiqueta(i.motivo) },
          { titulo: 'Desde', render: (i) => fecha(i.fecha_desde) },
          { titulo: 'Hasta', render: (i) => (i.fecha_hasta ? fecha(i.fecha_hasta) : 'Indeterminado') },
          { titulo: 'Levantada', render: (i) => fecha(i.fecha_levantamiento) },
          { titulo: 'Observaciones', render: (i) => i.observaciones || '—' },
        ]} />}
      </div>
    </Modal>
  )
}

export default function Socios() {
  const { tieneRol } = useSesion()
  const [filtros, setFiltros] = useState({ texto: '', estado: '' })
  const socios = useDatos('/socios', filtros)
  const sedes = useDatos('/sedes', { estado: 'ACTIVA' }, { inicial: [] })
  const [editando, setEditando] = useState(null)
  const [viendo, setViendo] = useState(null)

  return (
    <>
      <div className="encabezado">
        <div><h1>Socios</h1><p>Socios de la red. Un socio puede pedir libros de cualquier sede.</p></div>
        {tieneRol('ADMIN', 'BIBLIOTECARIO') && <button className="boton boton-primario" onClick={() => setEditando({})}>Nuevo socio</button>}
      </div>
      <section className="tarjeta">
        <div className="filtros">
          <div className="campo" style={{ flex: 1 }}>
            <label htmlFor="buscar-socio">Buscar</label>
            <input id="buscar-socio" placeholder="Nombre, documento, número de socio o email" value={filtros.texto}
              onChange={(e) => setFiltros({ ...filtros, texto: e.target.value })} />
          </div>
          <div className="campo">
            <label htmlFor="estado-socio">Estado</label>
            <select id="estado-socio" value={filtros.estado} onChange={(e) => setFiltros({ ...filtros, estado: e.target.value })}>
              <option value="">Todos</option><option value="HABILITADO">Habilitados</option><option value="INHABILITADO">Inhabilitados</option>
            </select>
          </div>
        </div>
        <Tabla cargando={socios.cargando} error={socios.error} filas={socios.datos} clave="id_socio"
          onFila={(s) => setViendo(s.id_socio)} columnas={[
            { titulo: 'Socio', render: (s) => <><span className="negrita">{s.apellido}, {s.nombre}</span><span className="secundario">{s.nro_socio}</span></> },
            { titulo: 'Documento', render: (s) => `${s.tipo_documento} ${s.nro_documento}` },
            { titulo: 'Email', campo: 'email' },
            { titulo: 'Sede de alta', campo: 'sede_alta' },
            { titulo: 'Estado', render: (s) => <Insignia valor={s.estado_efectivo} /> },
          ]} />
      </section>
      {editando && <FormularioSocio socio={editando.id_socio ? editando : null} sedes={sedes.datos}
        onCerrar={() => setEditando(null)}
        onGuardado={(socio) => { setEditando(null); socios.recargar(); setViendo(socio.id_socio) }} />}
      {viendo && !editando && <FichaSocio id={viendo} onCerrar={() => setViendo(null)} onCambio={socios.recargar}
        onEditar={(socio) => setEditando(socio)} />}
    </>
  )
}
