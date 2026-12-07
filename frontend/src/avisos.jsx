import { createContext, useCallback, useContext, useState } from 'react'

const ContextoAvisos = createContext(() => {})
let siguienteId = 1

export function ProveedorAvisos({ children }) {
  const [avisos, setAvisos] = useState([])

  const avisar = useCallback((texto, tipo = 'ok') => {
    const id = siguienteId++
    setAvisos((actuales) => [...actuales, { id, texto, tipo }])
    setTimeout(() => setAvisos((actuales) => actuales.filter((a) => a.id !== id)), 4000)
  }, [])

  return (
    <ContextoAvisos.Provider value={avisar}>
      {children}
      <div className="avisos" role="status" aria-live="polite">
        {avisos.map((aviso) => (
          <div key={aviso.id} className={`aviso-flotante ${aviso.tipo === 'error' ? 'error' : ''}`}>
            {aviso.texto}
          </div>
        ))}
      </div>
    </ContextoAvisos.Provider>
  )
}

export function useAvisos() {
  return useContext(ContextoAvisos)
}
