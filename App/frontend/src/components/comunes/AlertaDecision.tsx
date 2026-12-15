import { CircleAlert, CircleCheck, CircleX } from 'lucide-react'
import type { Decision } from '@/api/tipos'
import { porcentaje } from '@/lib/formato'
import { cn } from '@/lib/utils'

const ESTILOS = {
  Aprobar: { titulo: 'Aprobada', Icono: CircleCheck, caja: 'border-[#86efac] bg-[#f0fdf4] text-[#14532d]', trazo: '#15803d' },
  Revisar: { titulo: 'Revisión manual', Icono: CircleAlert, caja: 'border-[#fcd34d] bg-[#fffbeb] text-[#78350f]', trazo: '#b45309' },
  Rechazar: { titulo: 'No aprobada', Icono: CircleX, caja: 'border-[#fca5a5] bg-[#fef2f2] text-[#7f1d1d]', trazo: '#b91c1c' },
}

export function AlertaDecision({ decision, margen }: { decision: Decision; margen: number }) {
  const { titulo, Icono, caja, trazo } = ESTILOS[decision]
  const limite = porcentaje(margen, 0)
  const texto = {
    Aprobar: `La ganancia esperada es de +${limite} o más.`,
    Revisar: `La ganancia esperada está cerca del punto de equilibrio (entre −${limite} y +${limite}).`,
    Rechazar: `La ganancia esperada es de −${limite} o menos.`,
  }[decision]

  return (
    <div className={cn('mt-3.5 flex items-start gap-2.5 rounded-[10px] border p-3', caja)}>
      <Icono aria-hidden="true" color={trazo} className="mt-px size-5 flex-none" />
      <div>
        <div className="font-semibold">{titulo}</div>
        <div className="text-[13px]">{texto}</div>
      </div>
    </div>
  )
}
