import { usePlanPagos } from '@/api/consultas'
import { DescargaDocumento } from '@/components/comunes/DescargaDocumento'
import { Indicador } from '@/components/comunes/Indicador'
import { Tarjeta } from '@/components/comunes/Tarjeta'
import { dinero, dineroCorto, numero } from '@/lib/formato'
import { cn } from '@/lib/utils'

const COLUMNAS = ['Cuota', 'Pago', 'Interés', 'Abono a capital', 'Saldo']

export function PlanPagos({ solicitudId, monto, tasa }: { solicitudId: number; monto: number; tasa: number }) {
  const { data: plan, error } = usePlanPagos({ monto, tasa })

  return (
    <Tarjeta aria-labelledby="titulo-plan" className="flex flex-col gap-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 id="titulo-plan" className="text-base font-semibold">Plan de pagos</h2>
          <p className="mt-1 text-[13px] text-muted-foreground">
            Tabla de amortización con cuota fija: {dineroCorto(monto)} al {numero(tasa)} % anual a 36 meses.
          </p>
        </div>
        <DescargaDocumento key={solicitudId} solicitudId={solicitudId} />
      </div>
      {error && <p role="alert" className="text-sm text-destructive">{error.message}</p>}
      {plan && (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Indicador titulo="Cuota mensual" valor={dinero(plan.cuota)} />
            <Indicador titulo="Número de cuotas" valor={String(plan.cuotas.length)} />
            <Indicador titulo="Total de intereses" valor={dinero(plan.total_intereses)} />
            <Indicador titulo="Total a pagar" valor={dinero(plan.total_pagado)} />
          </div>
          <div role="region" aria-label="Tabla de cuotas" tabIndex={0} className="max-h-[360px] overflow-auto rounded-[10px] border">
            <table className="w-full min-w-[560px] text-[13px] tabular-nums">
              <thead className="sticky top-0 bg-[#fafafa] text-[#3f3f46] shadow-[0_1px_0_#e4e4e7]">
                <tr>
                  {COLUMNAS.map((c, i) => (
                    <th key={c} scope="col" className={cn('px-3 py-2.5 font-semibold', i === 0 ? 'text-left' : 'text-right')}>
                      {c}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {plan.cuotas.map((c) => (
                  <tr key={c.numero} className="border-b border-muted last:border-0 [&>td]:px-3 [&>td]:py-2">
                    <td>{c.numero}</td>
                    <td className="text-right">{dinero(c.pago)}</td>
                    <td className="text-right">{dinero(c.interes)}</td>
                    <td className="text-right">{dinero(c.abono_capital)}</td>
                    <td className="text-right font-medium">{dinero(c.saldo)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </Tarjeta>
  )
}
