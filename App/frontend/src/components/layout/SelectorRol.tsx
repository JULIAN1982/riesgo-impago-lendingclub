import { useLocation, useNavigate } from 'react-router'
import { useElegirRol } from '@/api/sesion'
import type { RolDemo } from '@/api/tipos'
import { Tarjeta } from '@/components/comunes/Tarjeta'
import { NOMBRE_ROL } from '@/lib/textos'

const PUEDE: Record<RolDemo, string> = {
  asesor: 'Evalúa solicitudes y consulta el historial.',
  analista: 'Lo mismo que el asesor. Además, ve qué movió la PD y cierra las revisiones.',
  cliente: 'Consulta una solicitud con ÁNGEL, con su número e identificación.',
}

/** Modo demostración: reemplaza la pantalla de la clave. */
export function SelectorRol() {
  const elegir = useElegirRol()
  const navegar = useNavigate()
  const { pathname } = useLocation()

  const entrar = (rol: RolDemo) =>
    elegir.mutate(rol, {
      onSuccess: () => {
        // Sin estado: no se abre la solicitud que consultó quien usó antes el navegador
        if (rol === 'cliente') void navegar('/agente', { replace: true, state: null })
        else if (pathname === '/agente') void navegar('/', { replace: true, state: null })
      },
    })

  return (
    <Tarjeta aria-labelledby="titulo-selector" className="mx-auto mt-10 w-full max-w-[460px] p-6">
      <h1 id="titulo-selector" className="text-xl font-bold">Entrar como:</h1>
      <div className="mt-4 flex flex-col gap-2.5">
        {(Object.keys(PUEDE) as RolDemo[]).map((rol) => (
          <button
            key={rol}
            type="button"
            disabled={elegir.isPending}
            aria-describedby={`puede-${rol}`}
            aria-label={NOMBRE_ROL[rol]}
            onClick={() => entrar(rol)}
            className="rounded-lg border border-input bg-card px-4 py-3 text-left outline-none hover:bg-muted focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 disabled:opacity-50"
          >
            <span className="block text-[15px] font-semibold">{NOMBRE_ROL[rol]}</span>
            <span id={`puede-${rol}`} className="block text-[13px] text-muted-foreground">{PUEDE[rol]}</span>
          </button>
        ))}
      </div>
      {elegir.error && <p role="alert" className="mt-3 text-sm text-destructive">{elegir.error.message}</p>}
      <p className="mt-4 text-[13px] text-muted-foreground">Para cambiar de rol, usa «Salir».</p>
    </Tarjeta>
  )
}
