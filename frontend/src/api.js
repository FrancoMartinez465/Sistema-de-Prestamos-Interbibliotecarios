// Cliente HTTP de la aplicación: fetch + JSON + cookie de sesión.
// Todas las pantallas consumen la API a través de esta función.

const TIEMPO_ESPERA_MS = 15000

export class ErrorApi extends Error {
  constructor(mensaje, codigo, estado) {
    super(mensaje)
    this.codigo = codigo
    this.estado = estado
  }
}

export async function api(ruta, { metodo = 'GET', datos, consulta } = {}) {
  const url = new URL(`/api${ruta}`, window.location.origin)
  Object.entries(consulta || {}).forEach(([clave, valor]) => {
    if (valor !== undefined && valor !== null && valor !== '') url.searchParams.set(clave, valor)
  })

  const control = new AbortController()
  const temporizador = setTimeout(() => control.abort(), TIEMPO_ESPERA_MS)
  let respuesta
  try {
    respuesta = await fetch(url, {
      method: metodo,
      credentials: 'same-origin',
      headers: datos !== undefined ? { 'Content-Type': 'application/json' } : {},
      body: datos !== undefined ? JSON.stringify(datos) : undefined,
      signal: control.signal,
    })
  } catch (error) {
    if (error.name === 'AbortError') {
      throw new ErrorApi('El servidor tardó demasiado en responder. Intente nuevamente.', 'TIEMPO_AGOTADO', 0)
    }
    throw new ErrorApi('No se pudo conectar con el servidor. Verifique que el backend esté en ejecución.', 'SIN_CONEXION', 0)
  } finally {
    clearTimeout(temporizador)
  }

  if (respuesta.status === 204) return null
  let cuerpo = null
  try {
    cuerpo = await respuesta.json()
  } catch {
    if (respuesta.ok) throw new ErrorApi('La respuesta del servidor no es válida.', 'RESPUESTA_INVALIDA', respuesta.status)
  }

  if (!respuesta.ok) {
    if (respuesta.status === 401 && !ruta.startsWith('/auth/login')) {
      window.dispatchEvent(new Event('sesion-vencida'))
    }
    const error = cuerpo?.error
    throw new ErrorApi(error?.mensaje || `Error ${respuesta.status}`, error?.codigo || 'ERROR', respuesta.status)
  }
  return cuerpo
}

export const get = (ruta, consulta) => api(ruta, { consulta })
export const post = (ruta, datos = {}) => api(ruta, { metodo: 'POST', datos })
export const put = (ruta, datos = {}) => api(ruta, { metodo: 'PUT', datos })
export const del = (ruta) => api(ruta, { metodo: 'DELETE' })
