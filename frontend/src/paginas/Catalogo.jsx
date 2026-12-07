import { useState } from 'react'
import { Link } from 'react-router-dom'
import { get, post, put } from '../api'
import { useDatos, useOperacion } from '../hooks'
import { useSesion } from '../sesion'
import Tabla from '../componentes/Tabla'
import Modal from '../componentes/Modal'
import { Campo, cuerpo, useFormulario } from '../componentes/Campo'
import { Alerta, Pestanas } from '../componentes/ui'

// ------------------------------------------------------------------ libros
const CAMPOS_LIBRO = ['isbn', 'titulo', 'subtitulo', 'id_editorial', 'id_categoria', 'anio_edicion', 'nro_edicion',
  'idioma', 'cantidad_paginas']

function FormularioLibro({ libro, onCerrar, onGuardado }) {
  const editoriales = useDatos('/editoriales', {}, { inicial: [] })
  const categorias = useDatos('/categorias', {}, { inicial: [] })
  const autores = useDatos('/autores', {}, { inicial: [] })
  const inicial = libro
    ? { ...CAMPOS_LIBRO.reduce((acc, c) => ({ ...acc, [c]: libro[c] == null ? '' : String(libro[c]) }), {}),
      autores: (libro.autores || []).map((a) => String(a.id_autor)) }
    : { idioma: 'Español', autores: [] }
  const { valores, cambiar } = useFormulario(inicial)
  const { ejecutar, procesando, error } = useOperacion()

  async function guardar(evento) {
    evento.preventDefault()
    const datos = cuerpo(valores, ['id_editorial', 'id_categoria', 'anio_edicion', 'nro_edicion', 'cantidad_paginas', 'autores'])
    datos.autores = (valores.autores || []).map(Number)
    const ok = await ejecutar(() => (libro ? put(`/libros/${libro.id_libro}`, datos) : post('/libros', datos)),
      libro ? 'Libro actualizado' : 'Libro agregado al catálogo')
    if (ok) onGuardado()
  }

  const aOpciones = (lista, clave, texto) => lista.map((x) => ({ valor: String(x[clave]), texto: texto(x) }))
  return (
    <Modal titulo={libro ? `Editar "${libro.titulo}"` : 'Nuevo libro'} onCerrar={onCerrar} ancho
      pie={<><button className="boton" onClick={onCerrar}>Cancelar</button>
        <button className="boton boton-primario" form="form-libro" disabled={procesando}>Guardar</button></>}>
      <Alerta error={error} />
      <form id="form-libro" className="formulario" onSubmit={guardar}>
        <Campo etiqueta="Título" nombre="titulo" valores={valores} cambiar={cambiar} obligatorio anchoCompleto />
        <Campo etiqueta="Subtítulo" nombre="subtitulo" valores={valores} cambiar={cambiar} anchoCompleto />
        <Campo etiqueta="ISBN" nombre="isbn" valores={valores} cambiar={cambiar} obligatorio ayuda="10 o 13 dígitos; los guiones son opcionales" />
        <Campo etiqueta="Idioma" nombre="idioma" valores={valores} cambiar={cambiar} />
        <Campo etiqueta="Editorial" nombre="id_editorial" tipo="select" valores={valores} cambiar={cambiar} obligatorio
          opciones={aOpciones(editoriales.datos, 'id_editorial', (e) => e.nombre)} />
        <Campo etiqueta="Categoría" nombre="id_categoria" tipo="select" valores={valores} cambiar={cambiar} obligatorio
          opciones={aOpciones(categorias.datos, 'id_categoria', (c) => c.nombre)} />
        <Campo etiqueta="Año de edición" nombre="anio_edicion" tipo="number" valores={valores} cambiar={cambiar} />
        <Campo etiqueta="Páginas" nombre="cantidad_paginas" tipo="number" valores={valores} cambiar={cambiar} />
        <Campo etiqueta="Autores" nombre="autores" tipo="casillas" valores={valores} cambiar={cambiar} obligatorio anchoCompleto
          opciones={aOpciones(autores.datos, 'id_autor', (a) => `${a.apellido}, ${a.nombre}`)}
          ayuda="Seleccione al menos uno. Si falta, agréguelo en la pestaña Autores." />
      </form>
    </Modal>
  )
}

function Libros({ puedeEditar }) {
  const [filtros, setFiltros] = useState({ texto: '', id_categoria: '' })
  const libros = useDatos('/libros', filtros)
  const categorias = useDatos('/categorias', {}, { inicial: [] })
  const [editando, setEditando] = useState(null)
  const { ejecutar } = useOperacion()

  const abrirEdicion = async (id) => {
    const libro = await ejecutar(() => get(`/libros/${id}`))
    if (libro) setEditando(libro)
  }

  return (
    <section className="tarjeta">
      <div className="filtros">
        <div className="campo" style={{ flex: 1 }}>
          <label htmlFor="buscar-libro">Buscar</label>
          <input id="buscar-libro" placeholder="Título, ISBN o autor" value={filtros.texto}
            onChange={(e) => setFiltros({ ...filtros, texto: e.target.value })} />
        </div>
        <div className="campo">
          <label htmlFor="categoria-libro">Categoría</label>
          <select id="categoria-libro" value={filtros.id_categoria} onChange={(e) => setFiltros({ ...filtros, id_categoria: e.target.value })}>
            <option value="">Todas</option>
            {categorias.datos.map((c) => <option key={c.id_categoria} value={c.id_categoria}>{c.nombre}</option>)}
          </select>
        </div>
        {puedeEditar && <button className="boton boton-primario" onClick={() => setEditando({})}>Nuevo libro</button>}
      </div>
      <Tabla cargando={libros.cargando} error={libros.error} filas={libros.datos} clave="id_libro" columnas={[
        { titulo: 'Libro', render: (l) => <><span className="negrita">{l.titulo}</span><span className="secundario">{l.autores_texto}</span></> },
        { titulo: 'ISBN', render: (l) => <code>{l.isbn}</code> },
        { titulo: 'Editorial', campo: 'editorial' },
        { titulo: 'Categoría', campo: 'categoria' },
        { titulo: 'Año', campo: 'anio_edicion', clase: 'numero' },
        { titulo: '', clase: 'numero', render: (l) => (
          <div className="fila-acciones">
            <Link className="boton boton-chico" to={`/disponibilidad?id_libro=${l.id_libro}`}>Disponibilidad</Link>
            {puedeEditar && <button className="boton boton-chico" onClick={() => abrirEdicion(l.id_libro)}>Editar</button>}
          </div>) },
      ]} />
      {editando && <FormularioLibro libro={editando.id_libro ? editando : null} onCerrar={() => setEditando(null)}
        onGuardado={() => { setEditando(null); libros.recargar() }} />}
    </section>
  )
}

// ------------------------------------------- autores, editoriales y categorías
const SIMPLES = {
  autores: {
    ruta: '/autores', clave: 'id_autor', singular: 'autor',
    campos: [['nombre', 'Nombre', true], ['apellido', 'Apellido', true], ['nacionalidad', 'Nacionalidad', false]],
    columnas: [{ titulo: 'Apellido', campo: 'apellido' }, { titulo: 'Nombre', campo: 'nombre' }, { titulo: 'Nacionalidad', campo: 'nacionalidad' }],
  },
  editoriales: {
    ruta: '/editoriales', clave: 'id_editorial', singular: 'editorial',
    campos: [['nombre', 'Nombre', true], ['pais', 'País', false]],
    columnas: [{ titulo: 'Editorial', campo: 'nombre' }, { titulo: 'País', campo: 'pais' }],
  },
  categorias: {
    ruta: '/categorias', clave: 'id_categoria', singular: 'categoría',
    campos: [['nombre', 'Nombre', true], ['descripcion', 'Descripción', false]],
    columnas: [{ titulo: 'Categoría', campo: 'nombre' }, { titulo: 'Descripción', campo: 'descripcion' }],
  },
}

function AbmSimple({ tipo, puedeEditar }) {
  const config = SIMPLES[tipo]
  const lista = useDatos(config.ruta)
  const [editando, setEditando] = useState(null)
  const formulario = useFormulario({})
  const { ejecutar, procesando, error, setError } = useOperacion()

  const abrir = (registro) => {
    formulario.setValores(config.campos.reduce((acc, [c]) => ({ ...acc, [c]: registro?.[c] ?? '' }), {}))
    setError(null)
    setEditando(registro || {})
  }
  const guardar = async (evento) => {
    evento.preventDefault()
    const id = editando[config.clave]
    const ok = await ejecutar(() => (id ? put(`${config.ruta}/${id}`, formulario.valores) : post(config.ruta, cuerpo(formulario.valores))),
      id ? 'Cambios guardados' : 'Registro creado')
    if (!ok) return
    setEditando(null)
    lista.recargar()
  }

  return (
    <section className="tarjeta">
      {puedeEditar && (
        <div className="filtros" style={{ justifyContent: 'flex-end' }}>
          <button className="boton boton-primario" onClick={() => abrir(null)}>Nuevo {config.singular}</button>
        </div>
      )}
      <Tabla cargando={lista.cargando} error={lista.error} filas={lista.datos} clave={config.clave} columnas={[
        ...config.columnas,
        ...(puedeEditar ? [{ titulo: '', clase: 'numero', render: (r) => <button className="boton boton-chico" onClick={() => abrir(r)}>Editar</button> }] : []),
      ]} />
      {editando && (
        <Modal titulo={editando[config.clave] ? `Editar ${config.singular}` : `Nuevo ${config.singular}`} onCerrar={() => setEditando(null)}
          pie={<><button className="boton" onClick={() => setEditando(null)}>Cancelar</button>
            <button className="boton boton-primario" form="form-simple" disabled={procesando}>Guardar</button></>}>
          <Alerta error={error} />
          <form id="form-simple" className="formulario" onSubmit={guardar}>
            {config.campos.map(([nombre, etiqueta, obligatorio]) => (
              <Campo key={nombre} etiqueta={etiqueta} nombre={nombre} valores={formulario.valores}
                cambiar={formulario.cambiar} obligatorio={obligatorio} />
            ))}
          </form>
        </Modal>
      )}
    </section>
  )
}

export default function Catalogo() {
  const { tieneRol } = useSesion()
  const puedeEditar = tieneRol('ADMIN', 'BIBLIOTECARIO')
  const [pestana, setPestana] = useState('libros')

  return (
    <>
      <div className="encabezado">
        <div><h1>Catálogo</h1><p>Obras de la red. Cada libro se carga una vez; sus copias físicas son los ejemplares.</p></div>
      </div>
      <Pestanas activa={pestana} onCambiar={setPestana} opciones={[
        ['libros', 'Libros'], ['autores', 'Autores'], ['editoriales', 'Editoriales'], ['categorias', 'Categorías']]} />
      {pestana === 'libros' ? <Libros puedeEditar={puedeEditar} /> : <AbmSimple key={pestana} tipo={pestana} puedeEditar={puedeEditar} />}
    </>
  )
}
