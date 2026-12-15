import { useSesion } from '@/api/sesion'

export function FranjaDemo() {
  if (!useSesion().data?.demo) return null
  return (
    <p role="note" className="border-b border-[#fcd34d] bg-[#fef3c7] px-6 py-2 text-center text-[13px] font-medium text-[#78350f]">
      Modo demostración: el acceso por roles no está protegido. Datos ficticios.
    </p>
  )
}
