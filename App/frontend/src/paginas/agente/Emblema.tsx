const CUOTAS = Array.from({ length: 36 }, (_, i) => {
  const angulo = -Math.PI / 2 + (i * 2 * Math.PI) / 36
  return {
    left: `${(50 + 45 * Math.cos(angulo)).toFixed(2)}%`,
    top: `${(52 + 45 * Math.sin(angulo)).toFixed(2)}%`,
    color: i % 3 === 0 ? '#ffd23f' : '#f2b866',
    animationDelay: `${(i * 0.09).toFixed(2)}s`,
  }
})

// Del ala izquierda; la derecha es su reflejo
const PLUMAS = [
  { rx: 62, giro: -58, opacidad: 0.55 },
  { rx: 70, giro: -42, opacidad: 0.65 },
  { rx: 76, giro: -26, opacidad: 0.75 },
  { rx: 80, giro: -10, opacidad: 0.85 },
  { rx: 74, giro: 6, opacidad: 0.9 },
  { rx: 62, giro: 22, opacidad: 0.95 },
]

const ESTADOS = {
  listo: { texto: 'Listo para tus preguntas', punto: 'bg-[#34d399] animate-pulso motion-reduce:animate-none' },
  respondiendo: { texto: 'Respondiendo…', punto: 'bg-dorado animate-pulso motion-reduce:animate-none' },
  no_disponible: { texto: 'No disponible por ahora', punto: 'bg-[#a1a1aa]' },
}

export interface Dato {
  nombre: string
  cantidad: number
  color: string
}

interface Props {
  estado: keyof typeof ESTADOS
  leyenda: Dato[]
}

export function Emblema({ estado, leyenda }: Props) {
  return (
    <section
      aria-label="Emblema de ÁNGEL"
      className="relative min-h-[560px] min-w-0 flex-[1_1_460px] overflow-hidden bg-[radial-gradient(circle_at_50%_50%,#27272a_0%,#09090b_75%)]"
    >
      <div className="absolute top-4 left-[18px] z-2 flex flex-col items-start gap-2.5">
        <p className="font-codigo text-xs tracking-[0.12em] text-[#f2c48d]">ÁNGEL · GUARDIÁN DE TU CRÉDITO</p>
        <p className="inline-flex items-center gap-[7px] rounded-full border border-[#52525b] bg-[#18181b]/85 px-[11px] py-[5px] text-xs text-[#e4e4e7]">
          <span className={`size-[7px] rounded-full ${ESTADOS[estado].punto}`} />
          {ESTADOS[estado].texto}
        </p>
      </div>

      <div aria-hidden="true" className="absolute top-1/2 left-1/2 -mt-[220px] -ml-[220px] size-[440px] max-sm:scale-[.72]">
        <div className="absolute inset-0 animate-gira motion-reduce:animate-none">
          {CUOTAS.map(({ color, ...posicion }) => (
            <span
              key={posicion.animationDelay}
              className="absolute size-[7px] -translate-1/2 animate-titila rounded-full motion-reduce:animate-none"
              style={{ ...posicion, background: color, boxShadow: `0 0 10px ${color}` }}
            />
          ))}
        </div>
        <svg viewBox="0 0 440 440" className="absolute inset-0 size-full">
          <defs>
            <radialGradient id="aura">
              <stop offset="0%" stopColor="#f2b866" stopOpacity=".35" />
              <stop offset="100%" stopColor="#f2b866" stopOpacity="0" />
            </radialGradient>
            <linearGradient id="pluma">
              <stop offset="0%" stopColor="#fff6dd" />
              <stop offset="100%" stopColor="#e8a25a" />
            </linearGradient>
            <radialGradient id="moneda" cx="38%" cy="32%" r="70%">
              <stop offset="0%" stopColor="#ffe9b8" />
              <stop offset="55%" stopColor="#e8a25a" />
              <stop offset="100%" stopColor="#8a5a33" />
            </radialGradient>
            <filter id="brillo" x="-50%" y="-50%" width="200%" height="200%">
              <feGaussianBlur stdDeviation="4" result="b" />
              <feMerge>
                <feMergeNode in="b" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>
          <circle cx="220" cy="230" r="170" fill="url(#aura)" />
          {[
            { cx: 148, eje: 214, lado: 1 },
            { cx: 292, eje: 226, lado: -1 },
          ].map(({ cx, eje, lado }) =>
            PLUMAS.map(({ rx, giro, opacidad }) => (
              <ellipse
                key={`${cx}${giro}`}
                cx={cx}
                cy="236"
                rx={rx}
                ry="13"
                transform={`rotate(${giro * lado} ${eje} 236)`}
                fill="url(#pluma)"
                opacity={opacidad}
              />
            )),
          )}
          <ellipse
            cx="220" cy="140" rx="44" ry="11"
            fill="none" stroke="#ffd23f" strokeWidth="5" filter="url(#brillo)"
            className="animate-titila motion-reduce:animate-none"
          />
          <circle cx="220" cy="236" r="56" fill="url(#moneda)" filter="url(#brillo)" />
          <circle cx="220" cy="236" r="46" fill="none" stroke="#fff6dd" strokeOpacity=".55" strokeWidth="2" />
          <text x="220" y="256" textAnchor="middle" className="font-titulo" fontSize="56" fontWeight="700" fill="#5a3a1f">$</text>
        </svg>
        <p className="absolute inset-x-0 bottom-[18px] text-center font-codigo text-[11px] max-sm:hidden tracking-[0.2em] text-[#a1a1aa]">
          TU PLAN DE PAGOS · 36 CUOTAS
        </p>
      </div>

      <dl className="absolute bottom-4 left-4 z-2 flex min-w-[190px] flex-col gap-1.5 rounded-[10px] border border-[#3f3f46] bg-[#09090b]/82 px-3 py-2.5 text-xs text-[#d4d4d8]">
        {leyenda.map(({ nombre, cantidad, color }) => (
          <div key={nombre} className="flex items-center gap-2">
            <span aria-hidden="true" className="size-2 rounded-full" style={{ background: color }} />
            <dt className="flex-1">{nombre}</dt>
            <dd className="font-codigo text-[#a1a1aa]">{cantidad}</dd>
          </div>
        ))}
      </dl>
    </section>
  )
}
