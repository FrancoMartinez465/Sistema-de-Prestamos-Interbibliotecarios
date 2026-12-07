import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { get, post } from './api'

const ContextoSesion = createContext(null)

export function ProveedorSesion({ children }) {
  const [usuario, setUsuario] = useState(null)
  const [cargando, setCargando] = useState(true)

  useEffect(() => {
    get('/auth/me')
      .then(setUsuario)
      .catch(() => setUsuario(null))
      .finally(() => setCargando(false))
    const alVencer = () => setUsuario(null)
    window.addEventListener('sesion-vencida', alVencer)
    return () => window.removeEventListener('sesion-vencida', alVencer)
  }, [])

  const login = useCallback(async (username, password) => {
    const datos = await post('/auth/login', { username, password })
    setUsuario(datos)
    return datos
  }, [])

  const logout = useCallback(async () => {
    try {
      await post('/auth/logout')
    } finally {
      setUsuario(null)
    }
  }, [])

  const tieneRol = useCallback((...roles) => Boolean(usuario && roles.includes(usuario.rol)), [usuario])

  return (
    <ContextoSesion.Provider value={{ usuario, cargando, login, logout, tieneRol }}>
      {children}
    </ContextoSesion.Provider>
  )
}

export function useSesion() {
  return useContext(ContextoSesion)
}
