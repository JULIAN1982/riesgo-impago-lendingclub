import type { Banda } from '@/api/tipos'
import { cn } from '@/lib/utils'

const COLORES: Record<Banda, string> = {
  A: 'bg-[#dcfce7] text-[#14532d]',
  B: 'bg-[#d1fae5] text-[#065f46]',
  C: 'bg-[#fef9c3] text-[#713f12]',
  D: 'bg-[#fde68a] text-[#78350f]',
  E: 'bg-[#fecaca] text-[#7f1d1d]',
}

export function InsigniaBanda({ banda, className }: { banda: Banda; className?: string }) {
  return (
    <span className={cn('inline-flex size-8 shrink-0 items-center justify-center rounded-lg font-bold', COLORES[banda], className)}>
      {banda}
    </span>
  )
}
