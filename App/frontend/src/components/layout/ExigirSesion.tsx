import { useId, useState, type FormEvent } from 'react'
import { Link, Outlet } from 'react-router'
import { useEntrar, useSesion } from '@/api/sesion'
import { Tarjeta } from '@/components/comunes/Tarjeta'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { SelectorRol } from './SelectorRol'

/** Las páginas que van dentro solo se ven con una sesión. Quien protege los datos es el servidor. */
export function ExigirSesion() {
  const { data, error, refetch } = useSesion()
  if (data?.rol) return <Outlet />
  if (data) return data.demo ? <SelectorRol /> : <Ingreso />
  if (!error) return <p role="status" className="text-sm text-muted-foreground">Comprobando la sesión…</p>
  return (
    <Tarjeta role="alert">
      <p className="text-sm">{error.message}</p>
      <Button variant="outline" className="mt-3 h-10 px-4" onClick={() => void refetch()}>Reintentar</Button>
    </Tarjeta>
  )
}

/** ÁNGEL es público, pero en modo demostración primero se elige el rol. */
export function ElegirRolEnDemo() {
  const { data, error } = useSesion()
  if (!data && !error) return <p role="status" className="text-sm text-muted-foreground">Comprobando la sesión…</p>
  return data?.demo && !data.rol && !data.cliente ? <SelectorRol /> : <Outlet />
}

function Ingreso() {
  const id = useId()
  const [clave, setClave] = useState('')
  const entrar = useEntrar()

  const enviar = (e: FormEvent) => {
    e.preventDefault()
    entrar.mutate(clave, { onError: () => setClave('') })
  }

  return (
    <Tarjeta aria-labelledby={`${id}-titulo`} className="mx-auto mt-10 w-full max-w-[420px] p-6">
      <h1 id={`${id}-titulo`} className="text-xl font-bold">Entrar a la aplicación</h1>
      <p className="mt-1 text-[13px] leading-normal text-muted-foreground">
        Evaluar e Historial son para el asesor y el analista. La sesión se cierra sola a las 8 horas.
      </p>
      <form onSubmit={enviar} className="mt-5 flex flex-col gap-3">
        <Label htmlFor={id}>Clave de acceso</Label>
        <Input
          id={id}
          type="password"
          autoComplete="off"
          autoFocus
          maxLength={200}
          value={clave}
          onChange={(e) => setClave(e.target.value)}
          aria-invalid={entrar.isError}
          aria-describedby={entrar.isError ? `${id}-error` : undefined}
          className="h-11"
        />
        {entrar.error && <p id={`${id}-error`} role="alert" className="text-sm text-destructive">{entrar.error.message}</p>}
        <Button type="submit" disabled={!clave || entrar.isPending} className="h-11 text-[15px] font-semibold">
          {entrar.isPending ? 'Comprobando…' : 'Entrar'}
        </Button>
      </form>
      <p className="mt-5 border-t pt-4 text-[13px] text-muted-foreground">
        ¿Eres solicitante?{' '}
        <Link to="/agente" className="font-medium text-foreground underline underline-offset-4">Consulta tu solicitud con ÁNGEL</Link>
      </p>
    </Tarjeta>
  )
}
