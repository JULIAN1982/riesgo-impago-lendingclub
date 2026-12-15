import { ChevronDown } from 'lucide-react'
import type { AcercaModelo, Metrica } from '@/api/tipos'
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from '@/components/ui/collapsible'
import { dia, medida, numero, porcentaje } from '@/lib/formato'
import { NOMBRE_MODO } from '@/lib/textos'
import { NOMBRE_CONJUNTO } from './textos'

const METRICAS: { clave: Metrica; nombre: string; significado: string }[] = [
  { clave: 'auc', nombre: 'AUC', significado: 'Separación entre quienes pagan y quienes no. 0,5 es azar y 1 es perfecta.' },
  { clave: 'gini', nombre: 'Gini', significado: 'La misma separación en otra escala: 2 × AUC − 1.' },
  { clave: 'ks', nombre: 'KS', significado: 'Mayor distancia entre las distribuciones de la PD de los dos grupos.' },
  { clave: 'brier', nombre: 'Brier', significado: 'Error cuadrático medio de la PD. Menor es mejor.' },
  { clave: 'ece', nombre: 'ECE', significado: 'Distancia promedio entre la PD y el impago real. Menor es mejor.' },
]

const CELDA = 'py-2 pr-4 align-top'

export function DetalleTecnico({ modelo: m }: { modelo: AcercaModelo }) {
  const mejoras = [
    { nombre: 'Revisiones aprobadas', ...m.mejora_revisiones_aprobadas },
    { nombre: 'Revisiones rechazadas', ...m.mejora_revisiones_rechazadas },
  ]
  return (
    <Collapsible>
      <CollapsibleTrigger className="flex min-h-11 w-full items-center justify-between gap-2 rounded-xl border bg-card px-5 py-3 text-left text-base font-semibold [&[data-state=open]>svg]:rotate-180">
        Detalle técnico
        <ChevronDown aria-hidden="true" className="size-4 shrink-0 transition-transform" />
      </CollapsibleTrigger>
      <CollapsibleContent className="mt-2 flex flex-col gap-5 rounded-xl border bg-card p-5">
        {/* tabIndex: en pantallas angostas la tabla se desplaza, también con el teclado */}
        <div tabIndex={0} role="region" aria-label="Medidas de los modelos" className="overflow-x-auto">
          <table className="w-full min-w-[680px] text-left text-[13px]">
            <thead className="text-xs text-muted-foreground">
              <tr className="border-b">
                <th scope="col" className="pr-4 pb-2 font-medium">Medida</th>
                {m.modelos.map((x) => (
                  <th key={x.modo} scope="col" className="pr-4 pb-2 font-medium">
                    {NOMBRE_MODO[x.modo]}
                    <span className="block font-normal">medido en {NOMBRE_CONJUNTO[x.conjunto].toLowerCase()}</span>
                  </th>
                ))}
                <th scope="col" className="pb-2 font-medium">Qué significa</th>
              </tr>
            </thead>
            <tbody>
              {METRICAS.map(({ clave, nombre, significado }) => (
                <tr key={clave} className="border-b">
                  <th scope="row" className={`${CELDA} font-semibold`}>{nombre}</th>
                  {m.modelos.map((x) => (
                    <td key={x.modo} className={`${CELDA} whitespace-nowrap tabular-nums`}>
                      {medida(x.metricas[clave])}
                      {x.ic95 && (
                        <span className="block text-xs text-muted-foreground">
                          IC 95 %: {medida(x.ic95[clave][0])} a {medida(x.ic95[clave][1])}
                        </span>
                      )}
                    </td>
                  ))}
                  <td className="py-2 align-top text-muted-foreground">{significado}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-[13px] text-muted-foreground">
          IC 95 %: intervalo de confianza por <i>bootstrap</i>, con {numero(m.repeticiones_bootstrap)} repeticiones sobre la prueba,
          evaluada el {dia(m.fecha_evaluacion)}.
          El modelo de Solicitud nueva no se evaluó en la prueba, por eso no tiene intervalos. Sus medidas no se comparan
          directamente con las del otro modelo, porque son de préstamos distintos.
        </p>
        <div>
          <h3 className="text-sm font-semibold">Mejora de la ganancia frente a aprobar todo</h3>
          <ul className="mt-1.5 text-[13px]">
            {mejoras.map(({ nombre, valor, ic95 }) => (
              <li key={nombre}>{nombre}: {porcentaje(valor)} (IC 95 %: {porcentaje(ic95[0])} a {porcentaje(ic95[1])})</li>
            ))}
          </ul>
        </div>
        <div>
          <h3 className="text-sm font-semibold">Versiones</h3>
          <dl className="mt-1.5 grid gap-x-6 gap-y-1.5 text-[13px] sm:grid-cols-2">
            {m.modelos.map((x) => (
              <div key={x.modo}>
                <dt className="text-muted-foreground">Modelo de {NOMBRE_MODO[x.modo]}</dt>
                <dd className="break-words">{x.version}</dd>
              </div>
            ))}
          </dl>
          <p className="mt-2 text-[13px] text-muted-foreground">
            {Object.entries(m.versiones).map(([nombre, version]) => `${nombre} ${version}`).join(' · ')}
          </p>
        </div>
      </CollapsibleContent>
    </Collapsible>
  )
}
