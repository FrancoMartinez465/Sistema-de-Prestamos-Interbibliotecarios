import { useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { useSesion } from '../sesion'
import { etiqueta } from '../formato'

const TODOS = ['ADMIN', 'BIBLIOTECARIO', 'LOGISTICA']

// Menú según la matriz de permisos (decisión 33).
const MENU = [
  { grupo: null, items: [{ ruta: '/', texto: 'Inicio', icono: '◧', roles: TODOS }] },
  {
    grupo: 'Circulación',
    items: [
      { ruta: '/prestamos', texto: 'Préstamos', icono: '⇄', roles: TODOS },
      { ruta: '/reservas', texto: 'Reservas', icono: '◷', roles: TODOS },
      { ruta: '/multas', texto: 'Multas', icono: '$', roles: TODOS },
    ],
  },
  { grupo: 'Logística', items: [{ ruta: '/remitos', texto: 'Remitos', icono: '▤', roles: TODOS }] },
  {
    grupo: 'Catálogo',
    items: [
      { ruta: '/catalogo', texto: 'Libros y autores', icono: '❏', roles: TODOS },
      { ruta: '/ejemplares', texto: 'Ejemplares', icono: '▦', roles: TODOS },
      { ruta: '/disponibilidad', texto: 'Disponibilidad', icono: '✓', roles: TODOS },
    ],
  },
  {
    grupo: 'Red',
    items: [
      { ruta: '/socios', texto: 'Socios', icono: '☺', roles: TODOS },
      { ruta: '/sedes', texto: 'Sedes', icono: '⌂', roles: TODOS },
      { ruta: '/usuarios', texto: 'Usuarios', icono: '⚿', roles: ['ADMIN'] },
    ],
  },
  {
    grupo: 'Consultas',
    items: [
      { ruta: '/reportes', texto: 'Reportes', icono: '▥', roles: TODOS },
      { ruta: '/notificaciones', texto: 'Notificaciones', icono: '✉', roles: TODOS },
    ],
  },
]

export default function Layout() {
  const { usuario, logout } = useSesion()
  const [abierta, setAbierta] = useState(false)
  const ubicacion = useLocation()

  return (
    <div className="app">
      <aside className={`lateral ${abierta ? 'abierta' : ''}`} onClick={() => setAbierta(false)}>
        <NavLink to="/" className="marca">
          <span className="marca-logo">RB</span>
          <span className="marca-texto">
            <strong>Red de Bibliotecas</strong>
            <span>Préstamos interbibliotecarios</span>
          </span>
        </NavLink>
        <nav className="nav" aria-label="Navegación principal">
          {MENU.map(({ grupo, items }) => {
            const visibles = items.filter((item) => item.roles.includes(usuario.rol))
            if (visibles.length === 0) return null
            return (
              <div key={grupo || 'inicio'}>
                {grupo && <div className="nav-grupo">{grupo}</div>}
                {visibles.map((item) => (
                  <NavLink key={item.ruta} to={item.ruta} end={item.ruta === '/'}
                    className={({ isActive }) => (isActive ? 'activo' : '')}>
                    <span className="nav-icono" aria-hidden="true">{item.icono}</span>
                    {item.texto}
                  </NavLink>
                ))}
              </div>
            )
          })}
          <div className="nav-grupo">Documentación</div>
          <a href="/api/docs/" target="_blank" rel="noreferrer">
            <span className="nav-icono" aria-hidden="true">{'{}'}</span>API (Swagger)
          </a>
        </nav>
        <div className="lateral-pie">
          <div className="usuario-nombre">{usuario.nombre} {usuario.apellido}</div>
          <div className="usuario-rol">{etiqueta(usuario.rol)} · Sede {usuario.sede}</div>
          <button type="button" className="boton boton-claro boton-chico" onClick={logout}>Cerrar sesión</button>
        </div>
      </aside>

      <div className="principal">
        <header className="barra-superior">
          <button type="button" className="boton boton-claro boton-chico" onClick={() => setAbierta(true)}
            aria-label="Abrir menú">☰ Menú</button>
          <strong>Red de Bibliotecas</strong>
        </header>
        <main className="contenido" key={ubicacion.pathname}>
          <Outlet />
        </main>
      </div>
    </div>
  )
}
