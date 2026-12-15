import { useState } from 'react'
import { TAMANO_PAGINA, useHistorial } from '@/api/consultas'
import type { IndicadoresHistorial } from '@/api/tipos'
import { Tarjeta } from '@/components/comunes/Tarjeta'
import { Button } from '@/components/ui/button'
import { numero, porcentaje } from '@/lib/formato'
import { useRetraso } from '@/lib/useRetraso'
import { cn } from '@/lib/utils'
import { BarraFiltros } from './BarraFiltros'
import { DetalleSolicitud } from './DetalleSolicitud'
import { paraApi, type Filtros } from './filtros'
import { TablaSolicitudes } from './TablaSolicitudes'
import { useVistaHistorial } from './vista'

/** Con espacio duro, para que el signo % no quede solo en otra línea. */
const proporcion = (valor: number | null | undefined) => (valor == null ? '—' : porcentaje(valor).replace(' ', '\u00a0'))

function Indicadores({ datos }: { datos?: IndicadoresHistorial }) {
  const tarjetas = [
    { titulo: 'Solicitudes evaluadas', valor: datos ? numero(datos.total) : '—' },
    { titulo: 'PD promedio', valor: proporcion(datos?.pd_promedio) },
    { titulo: 'Aprobadas', valor: proporcion(datos?.aprobadas), color: 'text-[#15803d]' },
    {
      titulo: 'En revisión / rechazadas',
      valor: datos?.total ? `${proporcion(datos.en_revision)} / ${proporcion(datos.rechazadas)}` : '—',
      color: 'text-[#b45309]',
    },
  ]
  return (
    <dl className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      {tarjetas.map(({ titulo, valor, color }) => (
        <div key={titulo} className="rounded-xl border bg-card p-4">
          <dt className="text-xs text-muted-foreground">{titulo}</dt>
          <dd className={cn('mt-1.5 text-xl font-bold sm:text-[26px] sm:leading-tight', color)}>{valor}</dd>
        </div>
      ))}
    </dl>
  )
}

export function PaginaHistorial() {
  const { inicial, recordar } = useVistaHistorial()
  const [filtros, setFiltros] = useState<Filtros>(inicial.filtros)
  const [pagina, setPagina] = useState(inicial.pagina)
  const [abierta, setAbierta] = useState(inicial.abierta)
  const busqueda = useRetraso(filtros.busqueda)
  const consulta = paraApi({ ...filtros, busqueda })
  const { data, error, isPlaceholderData, refetch } = useHistorial(consulta, pagina)

  const cambiarFiltros = (nuevos: Filtros) => {
    setFiltros(nuevos)
    setPagina(1)
  }

  const total = data?.total ?? 0
  const paginas = Math.max(1, Math.ceil(total / TAMANO_PAGINA))
  // La página de los datos que se ven, que puede ser la anterior mientras llega la nueva
  const primera = ((data?.pagina ?? 1) - 1) * TAMANO_PAGINA + 1

  let resumen = `Solicitudes ${numero(primera)} a ${numero(Math.min(primera + TAMANO_PAGINA - 1, total))} de ${numero(total)}`
  if (total === 0) resumen = Object.keys(consulta).length > 0 ? 'Ninguna solicitud cumple los filtros.' : 'Todavía no hay solicitudes evaluadas.'

  return (
    <>
      <div>
        <h1 className="text-2xl font-bold">Historial de solicitudes</h1>
        <p className="mt-1 text-sm text-muted-foreground">Solicitudes evaluadas en la aplicación, guardadas en la base de datos.</p>
      </div>
      <Indicadores datos={error ? undefined : data?.indicadores} />
      <Tarjeta aria-label="Solicitudes" className="flex flex-col gap-3.5 p-4">
        <BarraFiltros filtros={filtros} onCambiar={cambiarFiltros} />
        {error && (
          <div role="alert" className="text-sm">
            <p>{error.message}</p>
            <Button variant="outline" className="mt-3 h-10 px-4" onClick={() => void refetch()}>Reintentar</Button>
          </div>
        )}
        {!error && !data && <p role="status" className="text-sm text-muted-foreground">Cargando solicitudes…</p>}
        {!error && data && (
          <>
            {data.elementos.length > 0 && (
              <div className={cn('transition-opacity', isPlaceholderData && 'opacity-60')}>
                <TablaSolicitudes solicitudes={data.elementos} onAbrir={setAbierta} />
              </div>
            )}
            <div className="flex flex-wrap items-center justify-between gap-3 text-[13px] text-muted-foreground">
              <p role="status">{resumen}</p>
              {paginas > 1 && (
                <nav aria-label="Páginas" className="flex items-center gap-2.5">
                  <Button variant="outline" className="h-9 bg-card px-3 font-normal" disabled={pagina <= 1} onClick={() => setPagina(pagina - 1)}>
                    Anterior
                  </Button>
                  <span>Página {numero(pagina)} de {numero(paginas)}</span>
                  <Button variant="outline" className="h-9 bg-card px-3 font-normal" disabled={pagina >= paginas} onClick={() => setPagina(pagina + 1)}>
                    Siguiente
                  </Button>
                </nav>
              )}
            </div>
          </>
        )}
      </Tarjeta>
      <DetalleSolicitud
        id={abierta}
        onCerrar={() => setAbierta(null)}
        onVistaAnalista={() => recordar({ filtros, pagina, abierta })}
      />
    </>
  )
}
