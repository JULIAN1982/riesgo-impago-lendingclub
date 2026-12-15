import { LogOut } from 'lucide-react'
import { NavLink, useNavigate } from 'react-router'
import { useSalir, useSesion } from '@/api/sesion'
import { Button } from '@/components/ui/button'
import { NOMBRE_ROL } from '@/lib/textos'
import { cn } from '@/lib/utils'

const MENU = [
  { ruta: '/', texto: 'Evaluar' },
  { ruta: '/historial', texto: 'Historial' },
  { ruta: '/agente', texto: 'Agente' },
  { ruta: '/acerca', texto: 'Acerca del modelo' },
]

function SesionAbierta() {
  const sesion = useSesion().data
  const rol = sesion?.rol ?? (sesion?.cliente ? 'cliente' : null)
  const salir = useSalir()
  const navegar = useNavigate()
  if (!rol) return null
  return (
    <div className="flex items-center gap-2.5 text-sm sm:border-l sm:pl-3">
      {salir.error && <span role="alert" className="text-xs text-destructive">{salir.error.message}</span>}
      <span className="text-muted-foreground">{NOMBRE_ROL[rol]}</span>
      <Button
        variant="outline"
        disabled={salir.isPending}
        onClick={() => salir.mutate(undefined, { onSuccess: () => void navegar('/', { replace: true }) })}
        className="h-9 bg-card px-3 font-normal"
      >
        <LogOut aria-hidden="true" />
        Salir
      </Button>
    </div>
  )
}

export function Encabezado() {
  return (
    <header className="border-b bg-card">
      <div className="mx-auto flex max-w-[1280px] flex-wrap items-center justify-between gap-3 px-6 py-3.5">
        <div className="flex items-center gap-2.5">
          <div className="flex size-8 items-center justify-center rounded-lg bg-primary">
            <svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#ffffff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M3 3v18h18" />
              <path d="M7 15l4-4 3 3 5-6" />
            </svg>
          </div>
          <div>
            <div className="text-[15px] font-semibold">Riesgo de impago · PD</div>
            <div className="text-xs text-muted-foreground">LendingClub · préstamos a 36 meses</div>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <nav aria-label="Principal" className="flex flex-wrap gap-1">
            {MENU.map(({ ruta, texto }) => (
              <NavLink
                key={ruta}
                to={ruta}
                end
                className={({ isActive }) =>
                  cn(
                    'rounded-md px-3.5 py-2 text-sm text-muted-foreground hover:text-foreground',
                    isActive && 'bg-muted font-medium text-foreground',
                  )
                }
              >
                {texto}
              </NavLink>
            ))}
          </nav>
          <SesionAbierta />
        </div>
      </div>
    </header>
  )
}
