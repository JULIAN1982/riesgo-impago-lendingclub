import { useState } from 'react'
import type { ExplicacionShap, Formulario } from '@/api/tipos'
import { Tarjeta } from '@/components/comunes/Tarjeta'
import { Button } from '@/components/ui/button'
import { multiplicador, porcentaje, puntos } from '@/lib/formato'
import { CONCEPTOS_VISIBLES, aProbabilidad, efectoMaximo, prepararFilas, sumaDeEfectos } from './explicacion'

const SUBE = '#c2410c'
const BAJA = '#0f8a5f'

/** Sale del centro: a la izquierda baja el riesgo y a la derecha lo sube. */
function Barra({ efecto, maximo }: { efecto: number; maximo: number }) {
  const ancho = maximo > 0 ? (Math.abs(efecto) / maximo) * 50 : 0
  return (
    <div aria-hidden="true" className="relative h-7">
      <div
        data-testid="barra"
        className="absolute inset-y-1.5"
        style={
          efecto < 0
            ? { right: '50%', width: `${ancho}%`, background: BAJA, borderRadius: '4px 0 0 4px' }
            : { left: '50%', width: `${ancho}%`, background: SUBE, borderRadius: '0 4px 4px 0' }
        }
      />
      <div className="absolute inset-y-0 left-1/2 w-px -translate-x-1/2 bg-[#a1a1aa]" />
    </div>
  )
}

const NUMERO = 'py-1.5 pl-2 text-right whitespace-nowrap tabular-nums sm:pl-4'

export function TablaEfectos({ explicacion: e, opciones }: { explicacion: ExplicacionShap; opciones: Formulario['opciones'] }) {
  const [todas, setTodas] = useState(false)
  const filas = prepararFilas(e.contribuciones, opciones, todas)
  const maximo = efectoMaximo(e.contribuciones)
  const suma = sumaDeEfectos(e.contribuciones)
  const partida = aProbabilidad(e.base)

  return (
    <Tarjeta aria-labelledby="titulo-efectos">
      <h2 id="titulo-efectos" className="text-base font-semibold">Qué movió la PD de esta solicitud</h2>
      <div className="mt-3.5 flex flex-wrap items-center gap-x-5 gap-y-2 rounded-[10px] border p-3.5">
        <div>
          <div className="text-xs text-muted-foreground">PD de partida</div>
          <div className="text-2xl font-bold">{porcentaje(partida)}</div>
        </div>
        <span aria-hidden="true" className="text-xl text-muted-foreground">→</span>
        <div>
          <div className="text-xs text-muted-foreground">PD de la solicitud</div>
          <div className="text-2xl font-bold">{porcentaje(e.pd)}</div>
        </div>
        <p className="min-w-0 flex-[1_1_200px] text-[13px] text-muted-foreground">
          La PD de partida es la que asigna el modelo antes de mirar los datos de la solicitud.
        </p>
      </div>

      <table className="mt-4 w-full table-fixed border-collapse text-[13px]">
        <caption className="sr-only">Efecto de cada concepto en la PD, del mayor al menor</caption>
        <thead className="text-xs text-muted-foreground">
          <tr className="border-b align-bottom">
            <th scope="col" className="w-[36%] pb-2 text-left font-medium sm:w-[30%]">Concepto</th>
            <th scope="col" className="hidden w-[17%] pb-2 text-left font-medium sm:table-cell">Valor</th>
            <th scope="col" className="pb-2 font-medium">
              <span className="grid grid-cols-2">
                <span className="pr-1.5 text-right">
                  <i aria-hidden="true" className="mr-1 hidden size-2 sm:inline-block rounded-[2px]" style={{ background: BAJA }} />
                  Baja
                </span>
                <span className="pl-1.5 text-left">
                  Sube
                  <i aria-hidden="true" className="ml-1 hidden size-2 sm:inline-block rounded-[2px]" style={{ background: SUBE }} />
                </span>
              </span>
            </th>
            <th scope="col" className="w-[17%] pb-2 pl-2 text-right font-medium sm:w-[12%] sm:pl-4">Puntos</th>
            <th scope="col" className="w-[20%] pb-2 pl-2 text-right font-medium sm:w-[17%] sm:pl-4">
              <span className="sm:hidden">Multiplica</span>
              <span className="hidden sm:inline">Multiplica las posibilidades de impago</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {filas.map((f) => (
            <tr key={f.clave} className="border-b hover:bg-muted">
              <th scope="row" className="py-1.5 pr-2 text-left leading-tight font-medium">
                {f.nombre}
                {f.nombreEn && <span lang="en" className="block text-[11px] font-normal text-muted-foreground">{f.nombreEn}</span>}
                <span className="block text-xs font-normal sm:hidden">{f.valor}</span>
              </th>
              <td className="hidden py-1.5 pr-2 sm:table-cell">{f.valor}</td>
              <td className="p-0"><Barra efecto={f.efecto} maximo={maximo} /></td>
              <td className={NUMERO}>{puntos(f.efecto)}</td>
              <td className={NUMERO}>{multiplicador(f.efecto)}</td>
            </tr>
          ))}
        </tbody>
      </table>

      {e.contribuciones.length > CONCEPTOS_VISIBLES && (
        <Button variant="outline" aria-expanded={todas} className="mt-3.5 h-10 bg-card px-4 font-normal" onClick={() => setTodas(!todas)}>
          {todas ? `Ver solo los ${CONCEPTOS_VISIBLES} de mayor efecto` : `Ver los ${e.contribuciones.length} conceptos`}
        </Button>
      )}
      <div className="mt-3.5 border-t pt-3 text-xs leading-normal text-muted-foreground">
        <p data-testid="cuenta" className="text-[13px] text-foreground">
          Partida {puntos(e.base)} y conceptos {puntos(suma)} dan {puntos(e.base + suma)} puntos, que equivalen a una PD de {porcentaje(e.pd)}.
        </p>
        <p className="mt-1.5">
          Los puntos están en escala logit calibrada y se suman; los porcentajes de PD no. «×1,26» quiere decir que el dato
          multiplica por 1,26 las posibilidades de impago (impagos por cada pago cumplido), no la PD. Las cifras se muestran
          redondeadas. «Sin dato»: no se informó y el modelo usó su valor típico.
        </p>
      </div>
    </Tarjeta>
  )
}
