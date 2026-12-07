// Formato de fechas, montos y estados para mostrar en pantalla.

const ETIQUETAS = {
  // ejemplares
  DISPONIBLE: 'Disponible', RESERVADO: 'Reservado', EN_TRANSITO: 'En tránsito', EN_SEDE_DESTINO: 'En sede destino',
  PRESTADO: 'Prestado', PENDIENTE_RETORNO: 'Pendiente de retorno', EN_TRANSITO_RETORNO: 'Retornando',
  EN_REPARACION: 'En reparación', EXTRAVIADO: 'Extraviado', BAJA: 'Baja',
  BUENO: 'Bueno', REGULAR: 'Regular', DANIADO: 'Dañado', DESTRUIDO: 'Destruido',
  // préstamos
  SOLICITADO: 'Solicitado', EN_PREPARACION: 'En preparación', LISTO_PARA_RETIRO: 'Listo para retirar',
  ACTIVO: 'Activo', VENCIDO: 'Vencido', DEVUELTO: 'Devuelto', RECHAZADO: 'Rechazado', CANCELADO: 'Cancelado',
  LOCAL: 'Local', INTERBIBLIOTECARIO: 'Interbibliotecario',
  // remitos
  GENERADO: 'Generado', EMPAQUETADO: 'Empaquetado', DESPACHADO: 'Despachado', ARRIBADO: 'Arribado',
  RECIBIDO_CONFORME: 'Recibido conforme', RECIBIDO_CON_INCIDENCIAS: 'Recibido con incidencias', ANULADO: 'Anulado',
  ENVIO: 'Envío', RETORNO: 'Retorno', CONFORME: 'Conforme',
  // reservas, socios, sedes, multas
  PENDIENTE: 'Pendiente', ASIGNADA: 'Asignada', CUMPLIDA: 'Cumplida', CANCELADA: 'Cancelada', EXPIRADA: 'Expirada',
  HABILITADO: 'Habilitado', INHABILITADO: 'Inhabilitado', ACTIVA: 'Activa',
  PAGADA: 'Pagada', ANULADA: 'Anulada', ATRASO: 'Atraso', DANIO: 'Daño', EXTRAVIO: 'Extravío',
  MULTA_IMPAGA: 'Multa impaga', ADMINISTRATIVO: 'Administrativo',
  // roles y notificaciones
  ADMIN: 'Administrador', BIBLIOTECARIO: 'Bibliotecario', LOGISTICA: 'Logística',
  VENCIMIENTO_PROXIMO: 'Vence pronto', RESERVA_DISPONIBLE: 'Reserva disponible', MULTA: 'Multa',
  PRESTAMO_CANCELADO: 'Préstamo cancelado',
  ENVIADA: 'Enviada', FALLIDA: 'Fallida', EMAIL: 'Email', SMS: 'SMS',
  LUN: 'Lunes', MAR: 'Martes', MIE: 'Miércoles', JUE: 'Jueves', VIE: 'Viernes', SAB: 'Sábado', DOM: 'Domingo',
}

const TONOS = {
  ok: ['DISPONIBLE', 'ACTIVO', 'ACTIVA', 'HABILITADO', 'RECIBIDO_CONFORME', 'CONFORME', 'DEVUELTO', 'PAGADA',
    'CUMPLIDA', 'BUENO', 'ENVIADA', 'LISTO_PARA_RETIRO', 'ASIGNADA', 'RESERVA_DISPONIBLE'],
  aviso: ['RESERVADO', 'EN_TRANSITO', 'EN_SEDE_DESTINO', 'PENDIENTE_RETORNO', 'EN_TRANSITO_RETORNO', 'SOLICITADO',
    'EN_PREPARACION', 'EMPAQUETADO', 'DESPACHADO', 'ARRIBADO', 'PENDIENTE', 'REGULAR', 'VENCIMIENTO_PROXIMO',
    'EN_REPARACION', 'GENERADO'],
  peligro: ['VENCIDO', 'EXTRAVIADO', 'DANIADO', 'DESTRUIDO', 'RECIBIDO_CON_INCIDENCIAS', 'INHABILITADO', 'MULTA',
    'FALLIDA', 'BAJA', 'PRESTAMO_CANCELADO'],
  info: ['PRESTADO', 'INTERBIBLIOTECARIO', 'ENVIO', 'RETORNO'],
}

export function etiqueta(codigo) {
  if (codigo === null || codigo === undefined || codigo === '') return '—'
  return ETIQUETAS[codigo] || String(codigo).replaceAll('_', ' ').toLowerCase().replace(/^\w/, (c) => c.toUpperCase())
}

export function tono(codigo) {
  return Object.keys(TONOS).find((clave) => TONOS[clave].includes(codigo)) || ''
}

export function fecha(valor) {
  if (!valor) return '—'
  const [anio, mes, dia] = valor.slice(0, 10).split('-')
  return `${dia}/${mes}/${anio}`
}

export function fechaHora(valor) {
  if (!valor) return '—'
  return `${fecha(valor)} ${valor.slice(11, 16)}`
}

const PESOS = new Intl.NumberFormat('es-AR', { style: 'currency', currency: 'ARS' })
export function pesos(valor) {
  return valor === null || valor === undefined ? '—' : PESOS.format(valor)
}

export function porcentaje(valor) {
  return valor === null || valor === undefined ? '—' : `${valor.toLocaleString('es-AR')} %`
}

export function horas(valor) {
  if (valor === null || valor === undefined) return '—'
  const enteras = Math.floor(valor)
  const minutos = Math.round((valor - enteras) * 60)
  return minutos ? `${enteras} h ${minutos} min` : `${enteras} h`
}

// Opciones {valor, texto} para un <select> a partir de una lista de códigos.
export function opciones(codigos) {
  return codigos.map((codigo) => ({ valor: codigo, texto: etiqueta(codigo) }))
}
