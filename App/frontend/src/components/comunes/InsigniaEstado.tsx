import type { EstadoRequisito } from '@/api/tipos'
import { NOMBRE_ESTADO } from '@/lib/textos'
import { cn } from '@/lib/utils'

const COLORES: Record<EstadoRequisito, string> = {
  completo: 'bg-[#dcfce7] text-[#166534]',
  pendiente: 'bg-[#fef3c7] text-[#92400e]',
  en_espera: 'bg-[#f4f4f5] text-[#3f3f46]',
}

export function InsigniaEstado({ estado }: { estado: EstadoRequisito }) {
  return <span className={cn('flex-none rounded-full px-2.5 py-0.5 text-xs font-semibold', COLORES[estado])}>{NOMBRE_ESTADO[estado]}</span>
}
