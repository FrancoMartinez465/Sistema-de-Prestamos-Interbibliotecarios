import { useCallback, useEffect, useRef, useState } from 'react'
import { get } from './api'
import { useAvisos } from './avisos'

// Pide una ruta de la API y la vuelve a pedir cuando cambian los filtros.
export function useDatos(ruta, consulta = {}, { inicial = null, activo = true } = {}) {
  const [datos, setDatos] = useState(inicial)
  const [cargando, setCargando] = useState(activo)
  const [error, setError] = useState(null)
  const clave = JSON.stringify(consulta)
  const pedidoActual = useRef(0)

  const recargar = useCallback(async () => {
    if (!activo || !ruta) return
    const numero = ++pedidoActual.current
    setCargando(true)
    setError(null)
    try {
      const resultado = await get(ruta, JSON.parse(clave))
      if (numero === pedidoActual.current) setDatos(resultado)
    } catch (err) {
      if (numero === pedidoActual.current) setError(err)
    } finally {
      if (numero === pedidoActual.current) setCargando(false)
    }
  }, [ruta, clave, activo])

  useEffect(() => { recargar() }, [recargar])

  return { datos, cargando, error, recargar, setDatos }
}

// Ejecuta una operación con aviso de éxito o de error.
// Devuelve el resultado (o true si la API respondió sin cuerpo); si falla,
// muestra el error y devuelve undefined, así la pantalla corta con
// `if (!resultado) return`.
export function useOperacion() {
  const avisar = useAvisos()
  const [procesando, setProcesando] = useState(false)
  const [error, setError] = useState(null)

  const ejecutar = useCallback(async (operacion, mensajeExito) => {
    setProcesando(true)
    setError(null)
    try {
      const resultado = await operacion()
      if (mensajeExito) avisar(mensajeExito)
      return resultado ?? true
    } catch (err) {
      setError(err)
      avisar(err.message, 'error')
      return undefined
    } finally {
      setProcesando(false)
    }
  }, [avisar])

  return { ejecutar, procesando, error, setError }
}
