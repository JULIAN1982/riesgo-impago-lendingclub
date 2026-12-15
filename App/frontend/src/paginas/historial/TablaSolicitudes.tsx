import type { SolicitudResumen } from '@/api/tipos'
import { InsigniaBanda } from '@/components/comunes/InsigniaBanda'
import { InsigniaDecision } from '@/components/comunes/InsigniaDecision'
import { dineroCorto, fechaHora, porcentaje } from '@/lib/formato'
import { NOMBRE_MODO, SIN_DATO } from '@/lib/textos'
import { cn } from '@/lib/utils'

const COLUMNAS = ['Fecha', 'Cliente', 'Identificación', 'Modo', 'Propósito', 'Monto', 'PD', 'Banda', 'Decisión']
const NUMERICAS = ['Monto', 'PD']

export function TablaSolicitudes({ solicitudes, onAbrir }: { solicitudes: SolicitudResumen[]; onAbrir: (id: number) => void }) {
  return (
    <div role="region" aria-label="Tabla de solicitudes" tabIndex={0} className="overflow-x-auto rounded-[10px] border">
      <table className="w-full min-w-[1020px] text-[13px] tabular-nums">
        <thead className="border-b bg-[#fafafa] text-[#3f3f46]">
          <tr>
            {COLUMNAS.map((c) => (
              <th key={c} scope="col" className={cn('px-3 py-2.5 font-semibold', NUMERICAS.includes(c) ? 'text-right' : 'text-left')}>
                {c}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {solicitudes.map((s) => (
            <tr
              key={s.id}
              onClick={() => onAbrir(s.id)}
              className="cursor-pointer border-b border-muted last:border-0 hover:bg-[#fafafa] [&>td]:px-3 [&>td]:py-2"
            >
              <td className="whitespace-nowrap text-muted-foreground">{fechaHora(s.fecha)}</td>
              <td className="max-w-56 break-words">
                {/* El botón permite abrir el detalle con el teclado */}
                <button
                  type="button"
                  aria-label={`Ver solicitud ${s.id}: ${s.cliente_nombre ?? SIN_DATO}`}
                  onClick={(e) => {
                    e.stopPropagation()
                    onAbrir(s.id)
                  }}
                  className={cn(
                    'cursor-pointer rounded-sm text-left underline-offset-4 outline-none hover:underline focus-visible:ring-3 focus-visible:ring-ring/50',
                    s.cliente_nombre ? 'font-medium' : 'text-muted-foreground',
                  )}
                >
                  {s.cliente_nombre ?? SIN_DATO}
                </button>
              </td>
              <td className={cn(!s.cliente_identificacion && 'text-muted-foreground')}>{s.cliente_identificacion ?? SIN_DATO}</td>
              <td>{NOMBRE_MODO[s.modo]}</td>
              <td>{s.proposito ?? SIN_DATO}</td>
              <td className="text-right">{dineroCorto(s.monto)}</td>
              <td className="text-right font-semibold whitespace-nowrap">{porcentaje(s.pd)}</td>
              <td><InsigniaBanda banda={s.banda} className="size-[26px] rounded-md" /></td>
              <td><InsigniaDecision decision={s.decision} /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
