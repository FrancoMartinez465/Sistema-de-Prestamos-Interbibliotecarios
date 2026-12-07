import { useState } from 'react'
import { Link } from 'react-router-dom'
import { post } from '../api'
import { useDatos, useOperacion } from '../hooks'
import { useSesion } from '../sesion'
import { etiqueta, fechaHora } from '../formato'
import Tabla from '../componentes/Tabla'
import { Alerta, Indicador, Insignia } from '../componentes/ui'

function cantidad(datos) {
  return datos ? datos.length : '…'
}

export default function Inicio() {
  const { usuario, tieneRol } = useSesion()
  const abiertos = useDatos('/prestamos', { estado: 'ABIERTOS' })
  const vencidos = useDatos('/prestamos', { estado: 'VENCIDO' })
  const remitos = useDatos('/remitos', { estado: 'ABIERTOS' })
  const reservas = useDatos('/reservas', { estado: 'PENDIENTE' })
  const retornos = useDatos('/ejemplares', { estado: 'PENDIENTE_RETORNO' })
  const notificaciones = useDatos('/notificaciones')
  const { ejecutar, procesando } = useOperacion()
  const [resumen, setResumen] = useState(null)

  async function procesarVencimientos() {
    const resultado = await ejecutar(() => post('/vencimientos/procesar'), 'Vencimientos procesados')
    if (!resultado) return
    setResumen(resultado)
    ;[abiertos, vencidos, reservas, notificaciones].forEach((d) => d.recargar())
  }

  const remitosSede = (remitos.datos || []).filter((r) =>
    [r.id_sede_origen, r.id_sede_destino].includes(usuario.id_sede))

  return (
    <>
      <div className="encabezado">
        <div>
          <h1>Hola, {usuario.nombre}</h1>
          <p>{etiqueta(usuario.rol)} · Sede {usuario.sede}</p>
        </div>
        {tieneRol('ADMIN', 'BIBLIOTECARIO') && (
          <div className="acciones">
            <button type="button" className="boton" onClick={procesarVencimientos} disabled={procesando}>
              {procesando ? 'Procesando…' : 'Procesar vencimientos'}
            </button>
          </div>
        )}
      </div>

      {resumen && (
        <Alerta tipo="ok">
          Proceso del {fechaHora(resumen.fecha_proceso)}: {resumen.prestamos_vencidos} préstamo(s) vencido(s),{' '}
          {resumen.avisos_por_vencer} aviso(s) de vencimiento, {resumen.reservas_expiradas} reserva(s) expirada(s),{' '}
          {resumen.prestamos_no_retirados} préstamo(s) no retirado(s) cancelado(s) y{' '}
          {resumen.socios_rehabilitados} socio(s) rehabilitado(s).
        </Alerta>
      )}

      <div className="grilla grilla-4">
        <Indicador etiqueta="Préstamos abiertos" valor={cantidad(abiertos.datos)} detalle="Solicitados, en viaje o en manos del socio" />
        <Indicador etiqueta="Préstamos vencidos" valor={cantidad(vencidos.datos)} detalle="Fecha de devolución superada" destacado />
        <Indicador etiqueta="Remitos en curso" valor={cantidad(remitos.datos)} detalle="Generados, empaquetados o en tránsito" />
        <Indicador etiqueta={tieneRol('LOGISTICA') ? 'Pendientes de retorno' : 'Reservas en espera'}
          valor={tieneRol('LOGISTICA') ? cantidad(retornos.datos) : cantidad(reservas.datos)}
          detalle={tieneRol('LOGISTICA') ? 'Ejemplares para volver a su sede' : 'Socios esperando un ejemplar'} />
      </div>

      <div className="grilla grilla-2 separado">
        <section className="tarjeta">
          <div className="tarjeta-titulo">
            <div><h2>Remitos de mi sede</h2><p>Envíos y retornos que pasan por {usuario.sede}</p></div>
            <Link to="/remitos" className="boton boton-chico">Ver todos</Link>
          </div>
          <Tabla cargando={remitos.cargando} error={remitos.error} filas={remitosSede.slice(0, 6)} clave="id_remito"
            vacio="No hay remitos en curso para esta sede"
            columnas={[
              { titulo: 'Remito', render: (r) => <Link to={`/remitos/${r.id_remito}`}>{r.nro_remito}</Link> },
              { titulo: 'Ruta', render: (r) => `${r.sede_origen} → ${r.sede_destino}` },
              { titulo: 'Estado', render: (r) => <Insignia valor={r.estado_actual} /> },
            ]} />
        </section>

        <section className="tarjeta">
          <div className="tarjeta-titulo">
            <div><h2>Últimas notificaciones</h2><p>Avisos enviados a los socios</p></div>
            <Link to="/notificaciones" className="boton boton-chico">Ver todas</Link>
          </div>
          <Tabla cargando={notificaciones.cargando} error={notificaciones.error}
            filas={(notificaciones.datos || []).slice(0, 6)} clave="id_notificacion"
            columnas={[
              { titulo: 'Tipo', render: (n) => <Insignia valor={n.tipo} /> },
              { titulo: 'Socio', render: (n) => <>{n.socio}<span className="secundario">{fechaHora(n.fecha_envio)}</span></> },
            ]} />
        </section>
      </div>
    </>
  )
}
