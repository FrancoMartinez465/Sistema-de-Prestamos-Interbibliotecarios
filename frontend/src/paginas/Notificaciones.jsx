import { useState } from 'react'
import { useDatos } from '../hooks'
import { etiqueta, fechaHora, opciones } from '../formato'
import Tabla from '../componentes/Tabla'
import { Alerta, Insignia } from '../componentes/ui'

const TIPOS = ['LISTO_PARA_RETIRO', 'RESERVA_DISPONIBLE', 'VENCIMIENTO_PROXIMO', 'VENCIDO', 'MULTA', 'PRESTAMO_CANCELADO']

export default function Notificaciones() {
  const [filtros, setFiltros] = useState({ tipo: '', id_socio: '' })
  const notificaciones = useDatos('/notificaciones', filtros)
  const socios = useDatos('/socios', {}, { inicial: [] })
  const cambiar = (clave) => (e) => setFiltros({ ...filtros, [clave]: e.target.value })

  return (
    <>
      <div className="encabezado">
        <div><h1>Notificaciones</h1><p>Avisos a los socios generados automáticamente cuando cambia un préstamo o una reserva.</p></div>
      </div>
      <Alerta tipo="info">
        El envío es simulado: cada aviso queda registrado como enviado por email y se consulta aquí.
      </Alerta>
      <section className="tarjeta">
        <div className="filtros">
          <div className="campo">
            <label htmlFor="tipo-notif">Tipo</label>
            <select id="tipo-notif" value={filtros.tipo} onChange={cambiar('tipo')}>
              <option value="">Todos</option>
              {opciones(TIPOS).map((o) => <option key={o.valor} value={o.valor}>{o.texto}</option>)}
            </select>
          </div>
          <div className="campo" style={{ minWidth: 260 }}>
            <label htmlFor="socio-notif">Socio</label>
            <select id="socio-notif" value={filtros.id_socio} onChange={cambiar('id_socio')}>
              <option value="">Todos</option>
              {socios.datos.map((s) => <option key={s.id_socio} value={s.id_socio}>{s.apellido}, {s.nombre}</option>)}
            </select>
          </div>
        </div>
        <Tabla cargando={notificaciones.cargando} error={notificaciones.error} filas={notificaciones.datos}
          clave="id_notificacion" vacio="No hay notificaciones" columnas={[
            { titulo: 'Fecha', render: (n) => fechaHora(n.fecha_envio) },
            { titulo: 'Tipo', render: (n) => <Insignia valor={n.tipo} /> },
            { titulo: 'Socio', render: (n) => <>{n.socio}<span className="secundario">{n.email}</span></> },
            { titulo: 'Mensaje', render: (n) => <span style={{ display: 'block', maxWidth: 520 }}>{n.mensaje}</span> },
            { titulo: 'Canal', render: (n) => <>{etiqueta(n.canal)}<span className="secundario">{etiqueta(n.estado)}</span></> },
          ]} />
      </section>
    </>
  )
}
