import { useState } from 'react'
import { useSesion } from '../sesion'
import { Alerta } from '../componentes/ui'

export default function Login() {
  const { login } = useSesion()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState(null)
  const [enviando, setEnviando] = useState(false)

  async function ingresar(evento) {
    evento.preventDefault()
    setEnviando(true)
    setError(null)
    try {
      await login(username.trim(), password)
    } catch (err) {
      setError(err)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <div className="login">
      <section className="login-portada">
        <div>
          <div className="marca" style={{ padding: 0 }}>
            <span className="marca-logo">RB</span>
            <span className="marca-texto"><strong>Red de Bibliotecas Públicas</strong><span>Córdoba</span></span>
          </div>
          <h1>Préstamos interbibliotecarios</h1>
          <p>Un solo sistema para que cualquier socio acceda al catálogo de toda la red, sin importar en qué sede esté el libro.</p>
          <ul className="login-lista">
            <li>Préstamos locales e interbibliotecarios</li>
            <li>Remitos con trazabilidad en todo el trayecto</li>
            <li>Reservas con cola de espera y avisos al socio</li>
            <li>Devoluciones, multas y reportes de gestión</li>
          </ul>
        </div>
        <p className="pie-legal">TP Integrador 2026 · Desarrollo de Aplicaciones con Objetos · UTN FRC</p>
      </section>

      <section className="login-formulario">
        <form className="login-caja" onSubmit={ingresar}>
          <h2>Ingresar</h2>
          <p className="texto-suave" style={{ marginTop: 4 }}>Acceso exclusivo para el personal de la red.</p>
          <div className="campo">
            <label htmlFor="usuario">Usuario</label>
            <input id="usuario" autoComplete="username" value={username} autoFocus required
              onChange={(e) => setUsername(e.target.value)} />
          </div>
          <div className="campo">
            <label htmlFor="clave">Contraseña</label>
            <input id="clave" type="password" autoComplete="current-password" value={password} required
              onChange={(e) => setPassword(e.target.value)} />
          </div>
          <div className="separado"><Alerta error={error} /></div>
          <button type="submit" className="boton boton-primario" disabled={enviando}>
            {enviando ? 'Ingresando…' : 'Ingresar'}
          </button>
        </form>
      </section>
    </div>
  )
}
