import { useState } from 'react'
import { post, put } from '../api'
import { useDatos, useOperacion } from '../hooks'
import { etiqueta, opciones } from '../formato'
import Tabla from '../componentes/Tabla'
import Modal from '../componentes/Modal'
import { Campo, cuerpo, useFormulario } from '../componentes/Campo'
import { Alerta, Insignia } from '../componentes/ui'

const ROLES = opciones(['ADMIN', 'BIBLIOTECARIO', 'LOGISTICA'])

function FormularioEmpleado({ empleado, sedes, onCerrar, onGuardado }) {
  const nuevo = !empleado
  const { valores, cambiar } = useFormulario(nuevo
    ? { legajo: '', nombre: '', apellido: '', rol: 'BIBLIOTECARIO', id_sede: '', username: '', password: '' }
    : { nombre: empleado.nombre, apellido: empleado.apellido, rol: empleado.rol, id_sede: String(empleado.id_sede),
      activo: empleado.activo ? 'si' : 'no', password: '' })
  const { ejecutar, procesando, error } = useOperacion()

  async function guardar(evento) {
    evento.preventDefault()
    const datos = cuerpo(valores, ['id_sede'])
    if (!nuevo) datos.activo = valores.activo === 'si'
    const ok = await ejecutar(() => (nuevo ? post('/usuarios', datos) : put(`/usuarios/${empleado.id_empleado}`, datos)),
      nuevo ? 'Empleado creado' : 'Empleado actualizado')
    if (ok) onGuardado()
  }

  return (
    <Modal titulo={nuevo ? 'Nuevo empleado' : `Editar ${empleado.nombre} ${empleado.apellido}`} onCerrar={onCerrar}
      pie={<><button className="boton" onClick={onCerrar}>Cancelar</button>
        <button className="boton boton-primario" form="form-empleado" disabled={procesando}>Guardar</button></>}>
      <Alerta error={error} />
      <form id="form-empleado" className="formulario" onSubmit={guardar}>
        {nuevo && <Campo etiqueta="Legajo" nombre="legajo" valores={valores} cambiar={cambiar} obligatorio />}
        <Campo etiqueta="Nombre" nombre="nombre" valores={valores} cambiar={cambiar} obligatorio />
        <Campo etiqueta="Apellido" nombre="apellido" valores={valores} cambiar={cambiar} obligatorio />
        <Campo etiqueta="Rol" nombre="rol" tipo="select" opciones={ROLES} valores={valores} cambiar={cambiar} obligatorio />
        <Campo etiqueta="Sede" nombre="id_sede" tipo="select" valores={valores} cambiar={cambiar} obligatorio
          opciones={sedes.map((s) => ({ valor: String(s.id_sede), texto: s.nombre }))} />
        {nuevo && <Campo etiqueta="Usuario" nombre="username" valores={valores} cambiar={cambiar} obligatorio />}
        {!nuevo && <Campo etiqueta="Estado" nombre="activo" tipo="select" valores={valores} cambiar={cambiar}
          opciones={[{ valor: 'si', texto: 'Activo' }, { valor: 'no', texto: 'Inactivo' }]} />}
        <Campo etiqueta={nuevo ? 'Contraseña' : 'Nueva contraseña'} nombre="password" tipo="password" valores={valores}
          cambiar={cambiar} obligatorio={nuevo} autoComplete="new-password"
          ayuda={nuevo ? 'Mínimo 6 caracteres' : 'Dejar vacío para no cambiarla'} />
      </form>
    </Modal>
  )
}

export default function Usuarios() {
  const empleados = useDatos('/usuarios')
  const sedes = useDatos('/sedes', { estado: 'ACTIVA' }, { inicial: [] })
  const [editando, setEditando] = useState(null)

  return (
    <>
      <div className="encabezado">
        <div><h1>Usuarios</h1><p>Personal de la red y sus cuentas de acceso. Cada empleado tiene un rol y una sede.</p></div>
        <button className="boton boton-primario" onClick={() => setEditando({})}>Nuevo empleado</button>
      </div>
      <section className="tarjeta">
        <Tabla cargando={empleados.cargando} error={empleados.error} filas={empleados.datos} clave="id_empleado" columnas={[
          { titulo: 'Empleado', render: (e) => <><span className="negrita">{e.nombre} {e.apellido}</span><span className="secundario">Legajo {e.legajo}</span></> },
          { titulo: 'Usuario', render: (e) => <code>{e.username}</code> },
          { titulo: 'Rol', render: (e) => etiqueta(e.rol) },
          { titulo: 'Sede', campo: 'sede' },
          { titulo: 'Estado', render: (e) => <Insignia valor={e.activo && e.usuario_activo ? 'ACTIVO' : 'BAJA'}
            texto={e.activo && e.usuario_activo ? 'Activo' : 'Inactivo'} /> },
          { titulo: '', clase: 'numero', render: (e) => <button className="boton boton-chico" onClick={() => setEditando(e)}>Editar</button> },
        ]} />
      </section>
      {editando && <FormularioEmpleado empleado={editando.id_empleado ? editando : null} sedes={sedes.datos}
        onCerrar={() => setEditando(null)} onGuardado={() => { setEditando(null); empleados.recargar() }} />}
    </>
  )
}
