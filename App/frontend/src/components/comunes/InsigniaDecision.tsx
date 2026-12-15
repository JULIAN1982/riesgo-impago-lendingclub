import type { Decision } from '@/api/tipos'
import { cn } from '@/lib/utils'

const COLORES: Record<Decision, string> = {
  Aprobar: 'bg-[#dcfce7] text-[#14532d]',
  Revisar: 'bg-[#fef3c7] text-[#78350f]',
  Rechazar: 'bg-[#fee2e2] text-[#7f1d1d]',
}

export function InsigniaDecision({ decision }: { decision: Decision }) {
  return (
    <span className={cn('inline-block rounded-full px-2.5 py-[3px] text-xs font-semibold', COLORES[decision])}>{decision}</span>
  )
}
