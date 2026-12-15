import type { Politica, SolicitudEvaluada } from '@/api/tipos'
import { InsigniaBanda } from '@/components/comunes/InsigniaBanda'
import { Tarjeta } from '@/components/comunes/Tarjeta'
import { porcentaje, porcentajeConSigno } from '@/lib/formato'
import { AlertaDecision } from './AlertaDecision'

const ESCALA_MAXIMA = 0.6
const COLOR_BARRA = { Aprobar: '#15803d', Revisar: '#d97706', Rechazar: '#b91c1c' }

function rangoDeBanda(politica: Politica, nombre: string): string {
  const { pd_min, pd_max } = politica.bandas.find((b) => b.nombre === nombre)!
  if (pd_min === 0) return `PD hasta ${porcentaje(pd_max)}`
  if (pd_max === 1) return `PD mayor que ${porcentaje(pd_min)}`
  return `PD ${porcentaje(pd_min).replace(' %', '')} – ${porcentaje(pd_max)}`
}

const posicion = (pd: number) => `${Math.min(pd / ESCALA_MAXIMA, 1) * 100}%`

export function PanelResultado({ resultado: r, politica }: { resultado: SolicitudEvaluada; politica: Politica }) {
  const media = politica.pd_media[r.modo]
  return (
    <Tarjeta aria-labelledby="titulo-resultado">
      <div className="flex items-center justify-between gap-2">
        <h2 id="titulo-resultado" className="text-base font-semibold">Resultado</h2>
        <span className="text-xs text-muted-foreground">Modelo {r.modo === 'cliente_lc' ? 'con' : 'sin'} subgrado</span>
      </div>
      <div className="mt-4 flex flex-wrap items-end gap-2.5">
        <div className="text-[52px] leading-none font-bold">{porcentaje(r.pd)}</div>
        <div className="pb-1.5 text-[13px] text-muted-foreground">probabilidad de impago</div>
      </div>
      <div className="relative mt-3.5">
        <div
        role="meter"
        aria-label="Probabilidad de impago"
        aria-valuenow={Math.min(r.pd, ESCALA_MAXIMA) * 100}
        aria-valuemin={0}
        aria-valuemax={ESCALA_MAXIMA * 100}
        aria-valuetext={porcentaje(r.pd)}
        className="h-2 overflow-hidden rounded-full bg-border"
      >
        <div
          className="h-full"
          style={{ width: posicion(r.pd), background: COLOR_BARRA[r.decision] }}
        />
        </div>
        {/* Marca en la posición real de la PD media del modelo */}
        <div
          data-testid="marca-promedio"
          aria-hidden="true"
          className="absolute -inset-y-[3px] w-0.5 -translate-x-1/2 rounded-full bg-foreground ring-1 ring-card"
          style={{ left: posicion(media) }}
        />
      </div>
      <div className="relative mt-1.5 flex justify-between text-[11px] text-muted-foreground">
        <span>0 %</span>
        <span className="absolute -translate-x-1/2 whitespace-nowrap" style={{ left: posicion(media) }}>
          Promedio {porcentaje(media)}
        </span>
        <span>{porcentaje(ESCALA_MAXIMA, 0)}</span>
      </div>

      <div className="mt-[18px] grid grid-cols-2 gap-3">
        <div className="rounded-[10px] border p-3">
          <div className="text-xs text-muted-foreground">Banda de riesgo</div>
          <div className="mt-1.5 flex items-center gap-2">
            <InsigniaBanda banda={r.banda} />
            <span className="text-xs text-[#3f3f46]">{rangoDeBanda(politica, r.banda)}</span>
          </div>
        </div>
        <div className="rounded-[10px] border p-3">
          <div className="text-xs text-muted-foreground">Ganancia esperada</div>
          <div className="mt-1.5 text-xl font-semibold">{porcentajeConSigno(r.ganancia_esperada)}</div>
          <div className="text-[11px] text-muted-foreground">del monto · costo {porcentaje(politica.costo_operativo, 0)}</div>
        </div>
      </div>

      <AlertaDecision decision={r.decision} margen={politica.margen_revision} />
      {r.aviso && (
        <p className="mt-3 rounded-[10px] border border-[#fcd34d] bg-[#fffbeb] p-3 text-[13px] text-[#78350f]">{r.aviso}</p>
      )}
    </Tarjeta>
  )
}
