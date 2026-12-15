import { useId } from 'react'
import { Controller, useFormContext } from 'react-hook-form'
import type { Opcion } from '@/api/tipos'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { leerNumero, numero } from '@/lib/formato'
import { cn } from '@/lib/utils'
import { avisoDeRango, marcar, type Campo, type Valores } from './modelo'

interface Props {
  campo: Campo
  opciones?: Opcion[]
  nombre?: string
  nota?: string
  deshabilitado?: boolean
}

/** Un campo con su nombre en español y en inglés, y su nota, aviso o error. */
export function CampoEntrada({ campo, opciones, nombre = campo.nombre_es, nota, deshabilitado }: Props) {
  const id = useId()
  const { control } = useFormContext<Valores>()

  return (
    <Controller
      control={control}
      name={campo.clave}
      render={({ field, fieldState }) => {
        const valor = field.value ?? ''
        const error = deshabilitado ? undefined : fieldState.error?.message
        const aviso = deshabilitado ? null : avisoDeRango(campo, valor)
        const mensaje = error ?? aviso
        const aria = {
          id,
          'aria-invalid': error ? true : undefined,
          'aria-describedby': [nota && `${id}-nota`, mensaje && `${id}-mensaje`].filter(Boolean).join(' ') || undefined,
        }
        const etiqueta = (
          <label htmlFor={id} className="text-[13px] leading-tight font-medium">
            {nombre}
            <span lang="en" className="mt-0.5 block text-[11px] font-normal text-muted-foreground">
              {campo.nombre_en}
            </span>
          </label>
        )

        if (campo.tipo === 'casilla') {
          return (
            <div>
              <div className="flex min-h-10 items-center gap-2.5">
                <Checkbox {...aria} ref={field.ref} checked={valor !== ''} onCheckedChange={(v) => field.onChange(marcar(v === true))} />
                {etiqueta}
              </div>
              {error && <p id={`${id}-mensaje`} className="text-xs text-destructive">{error}</p>}
            </div>
          )
        }

        return (
          <div className="flex min-w-0 flex-col gap-1.5">
            {etiqueta}
            <div className="mt-auto flex flex-col gap-1">
              {campo.tipo === 'lista' ? (
                <Select value={valor} onValueChange={(v) => v && field.onChange(v)}>
                  <SelectTrigger {...aria} ref={field.ref} onBlur={field.onBlur} className="w-full bg-card px-3 data-[size=default]:h-10">
                    <SelectValue placeholder="Selecciona…" />
                  </SelectTrigger>
                  <SelectContent position="popper" className="max-h-72">
                    {opciones?.map((o) => (
                      <SelectItem key={o.valor} value={o.valor} className="min-h-8">
                        {o.nombre_es}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              ) : (
                <Input
                  {...aria}
                  ref={field.ref}
                  name={field.name}
                  value={deshabilitado ? '' : valor}
                  onChange={field.onChange}
                  onBlur={() => {
                    // Muestra el número como se interpretó: 12000 -> 12.000
                    const leido = campo.tipo === 'texto' ? null : leerNumero(valor)
                    if (leido !== null && numero(leido) !== valor) field.onChange(numero(leido))
                    field.onBlur()
                  }}
                  disabled={deshabilitado}
                  inputMode={campo.tipo === 'texto' ? 'text' : campo.tipo === 'entero' ? 'numeric' : 'decimal'}
                  autoComplete="off"
                  className="h-10 bg-card px-3"
                />
              )}
              {nota && <p id={`${id}-nota`} className="text-xs text-muted-foreground">{nota}</p>}
              {mensaje && (
                <p
                  id={`${id}-mensaje`}
                  className={cn('text-xs', error ? 'text-destructive' : 'text-[#92400e]')}
                >
                  {mensaje}
                </p>
              )}
            </div>
          </div>
        )
      }}
    />
  )
}
