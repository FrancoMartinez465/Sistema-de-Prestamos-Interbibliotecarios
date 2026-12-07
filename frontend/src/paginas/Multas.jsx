import { useState } from 'react'
import { post } from '../api'
import { useDatos, useOperacion } from '../hooks'
import { useSesion } from '../sesion'
import { etiqueta, fecha, pesos } from '../formato'
import Tabla from '../componentes/Tabla'
import { Indicador, Insignia, Pestanas } from '../componentes/ui'

const VISTAS = { pendientes: 'PENDIENTE', pagadas: 'PAGADA', todas: '' }

export default function Multas() {
  const { tieneRol } = useSesion()
  const [vista, setVista] = useState('pendientes')
  const multas = useDatos('/multas', { estado: VISTAS[vista] })
  const todas = useDatos('/multas', {}, { inicial: [] })
  const { ejecutar, procesando } = useOperacion()

  const pagar = async (multa) => {
    if (!(await ejecutar(() => post(`/multas/${multa.id_multa}/pagar`), `Pago registrado: ${pesos(multa.monto)}`))) return
    multas.recargar()
    todas.recargar()
  }
  const suma = (estado) => todas.datos.filter((m) => m.estado === estado).reduce((total, m) => total + m.monto, 0)

  return (
    <>
      <div className="encabezado">
        <div><h1>Multas</h1><p>Generadas al registrar devoluciones: por atraso, por daño o por extravío del material.</p></div>
      </div>
      <div className="grilla grilla-3">
        <Indicador etiqueta="Pendiente de cobro" valor={pesos(suma('PENDIENTE'))} destacado />
        <Indicador etiqueta="Cobrado" valor={pesos(suma('PAGADA'))} />
        <Indicador etiqueta="Multas emitidas" valor={todas.datos.length} />
      </div>
      <div className="separado">
        <Pestanas activa={vista} onCambiar={setVista} opciones={[['pendientes', 'Pendientes'], ['pagadas', 'Pagadas'], ['todas', 'Todas']]} />
      </div>
      <section className="tarjeta">
        <Tabla cargando={multas.cargando} error={multas.error} filas={multas.datos} clave="id_multa"
          vacio="No hay multas en este estado" columnas={[
            { titulo: 'Socio', render: (m) => <>{m.socio}<span className="secundario">{m.nro_socio}</span></> },
            { titulo: 'Préstamo', render: (m) => <>{m.nro_prestamo}<span className="secundario">{m.titulo}</span></> },
            { titulo: 'Motivo', render: (m) => etiqueta(m.motivo) },
            { titulo: 'Generada', render: (m) => fecha(m.fecha_generacion) },
            { titulo: 'Monto', clase: 'numero', render: (m) => <span className="negrita">{pesos(m.monto)}</span> },
            { titulo: 'Estado', render: (m) => <>{<Insignia valor={m.estado} />}{m.fecha_pago && <span className="secundario">{fecha(m.fecha_pago)}</span>}</> },
            { titulo: '', clase: 'numero', render: (m) => tieneRol('BIBLIOTECARIO') && m.estado === 'PENDIENTE' && (
              <button className="boton boton-chico boton-primario" disabled={procesando} onClick={() => pagar(m)}>Registrar pago</button>) },
          ]} />
      </section>
    </>
  )
}
