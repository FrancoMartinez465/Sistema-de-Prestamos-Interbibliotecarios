import { Navigate, Route, Routes } from 'react-router-dom'
import { useSesion } from './sesion'
import Layout from './componentes/Layout'
import { Cargando } from './componentes/ui'
import Login from './paginas/Login'
import Inicio from './paginas/Inicio'
import Sedes from './paginas/Sedes'
import Usuarios from './paginas/Usuarios'
import Socios from './paginas/Socios'
import Catalogo from './paginas/Catalogo'
import Ejemplares from './paginas/Ejemplares'
import Disponibilidad from './paginas/Disponibilidad'
import Prestamos from './paginas/Prestamos'
import Reservas from './paginas/Reservas'
import Multas from './paginas/Multas'
import Remitos from './paginas/Remitos'
import RemitoDetalle from './paginas/RemitoDetalle'
import Notificaciones from './paginas/Notificaciones'
import Reportes from './paginas/Reportes'

export default function App() {
  const { usuario, cargando } = useSesion()

  if (cargando) return <Cargando texto="Iniciando…" />
  if (!usuario) return <Login />

  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Inicio />} />
        <Route path="sedes" element={<Sedes />} />
        <Route path="socios" element={<Socios />} />
        <Route path="catalogo" element={<Catalogo />} />
        <Route path="ejemplares" element={<Ejemplares />} />
        <Route path="disponibilidad" element={<Disponibilidad />} />
        <Route path="prestamos" element={<Prestamos />} />
        <Route path="reservas" element={<Reservas />} />
        <Route path="multas" element={<Multas />} />
        <Route path="remitos" element={<Remitos />} />
        <Route path="remitos/:id" element={<RemitoDetalle />} />
        <Route path="notificaciones" element={<Notificaciones />} />
        <Route path="reportes" element={<Reportes />} />
        {usuario.rol === 'ADMIN' && <Route path="usuarios" element={<Usuarios />} />}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
