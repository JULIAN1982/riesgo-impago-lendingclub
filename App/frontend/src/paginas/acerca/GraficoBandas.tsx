import type { BandaEvaluada } from '@/api/tipos'
import { InsigniaBanda } from '@/components/comunes/InsigniaBanda'
import { numero, porcentaje } from '@/lib/formato'

const SERIES = [
  { clave: 'pd_media', nombre: 'PD media del modelo', color: '#71717a' },
  { clave: 'impago_real', nombre: 'Impago real', color: '#b45309' },
] as const

/** Dos barras por banda, desde cero y con su valor al lado: se lee igual sin el color. */
export function GraficoBandas({ bandas }: { bandas: BandaEvaluada[] }) {
  const maximo = Math.max(...bandas.flatMap((b) => [b.pd_media, b.impago_real]))
  return (
    <figure>
      <figcaption className="text-sm font-semibold">PD media e impago real por banda de riesgo</figcaption>
      <div aria-hidden="true" className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
        {SERIES.map((s) => (
          <span key={s.clave} className="flex items-center gap-1.5">
            <i className="size-2.5 rounded-[2px]" style={{ background: s.color }} />
            {s.nombre}
          </span>
        ))}
      </div>
      <ul className="mt-3.5 flex flex-col gap-3.5">
        {bandas.map((b) => (
          <li key={b.nombre} className="flex items-center gap-3">
            <div className="w-24 flex-none">
              <span className="sr-only">Banda </span>
              <InsigniaBanda banda={b.nombre} />
              <div className="mt-0.5 text-[11px] text-muted-foreground">{numero(b.prestamos)} préstamos</div>
            </div>
            <div className="flex min-w-0 flex-1 flex-col gap-0.5 border-l border-[#a1a1aa]">
              {SERIES.map((s) => (
                <div key={s.clave} className="flex items-center gap-2">
                  <span className="sr-only">{s.nombre}:</span>
                  {/* 56 px quedan para el valor de la barra más larga */}
                  <div
                    aria-hidden="true"
                    className="h-4 flex-none rounded-r-[4px]"
                    style={{ width: `calc((100% - 56px) * ${b[s.clave] / maximo})`, background: s.color }}
                  />
                  <span className="text-xs font-medium whitespace-nowrap tabular-nums">{porcentaje(b[s.clave])}</span>
                </div>
              ))}
            </div>
          </li>
        ))}
      </ul>
    </figure>
  )
}
