import type { SolicitudEvaluada } from '@/api/tipos'
import { EnlaceAngel } from '@/components/comunes/EnlaceAngel'

export function BannerAngel({ solicitud }: { solicitud?: SolicitudEvaluada }) {
  return (
    <section
      aria-labelledby="titulo-angel"
      className="flex flex-col items-start gap-4 rounded-2xl bg-[#18181b] px-6 py-8 sm:px-12 sm:py-10"
    >
      <h2 id="titulo-angel" className="text-[28px] leading-[1.15] font-bold text-white sm:text-4xl">
        ÁNGEL, el guardián de tu crédito
      </h2>
      <p className="text-base text-[#d4d4d8]">Te explica el estado de tu solicitud, lo que falta y tu plan de pagos.</p>
      <EnlaceAngel
        solicitud={solicitud}
        className="inline-flex min-h-12 items-center rounded-full bg-dorado px-7 text-[15px] font-semibold text-[#18181b] hover:bg-dorado/90"
      >
        Habla con ÁNGEL
      </EnlaceAngel>
    </section>
  )
}
