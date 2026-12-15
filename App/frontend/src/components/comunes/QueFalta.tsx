import type { EstadoRequisito, Requisito } from '@/api/tipos'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { NOMBRE_ESTADO } from '@/lib/textos'
import { InsigniaEstado } from './InsigniaEstado'
import { Tarjeta } from './Tarjeta'

const REVISION_ANALISTA = 'Revisión del analista' // exige la sesión del analista

const AYUDA_REVISION = {
  asesor: 'Solo la cambia el analista.',
  analista: 'Se cambia en la vista del analista.',
  editable: null,
}

interface Props {
  mensaje: string
  requisitos: Requisito[]
  /** Si está, se puede cambiar el estado de los requisitos. La revisión del analista, solo si es `editable`. */
  edicion?: {
    revision: keyof typeof AYUDA_REVISION
    guardando: boolean
    error?: string
    onCambiar: (requisitoId: number, estado: EstadoRequisito) => void
  }
}

export function QueFalta({ mensaje, requisitos, edicion }: Props) {
  const todoCompleto = requisitos.length > 0 && requisitos.every((r) => r.estado === 'completo')
  return (
    <Tarjeta aria-labelledby="titulo-falta">
      <h2 id="titulo-falta" className="text-base font-semibold">Qué falta para continuar</h2>
      <p className="mt-1 text-[13px] text-muted-foreground">{todoCompleto ? 'No hay requisitos pendientes.' : mensaje}</p>
      {requisitos.length > 0 && (
        <ul className="mt-3.5 flex flex-col gap-2.5">
          {requisitos.map((r) => {
            // "Soporte de ingresos (certificado…)": el paréntesis va como detalle
            const [, nombre, detalle] = r.nombre.match(/^(.*?)(?: \((.*)\))?$/)!
            const ayuda = edicion && r.nombre === REVISION_ANALISTA ? AYUDA_REVISION[edicion.revision] : null
            return (
              <li key={r.id} className="flex items-start justify-between gap-2.5 text-[13px] leading-[1.45]">
                <div>
                  <strong className="font-semibold">{nombre}</strong>
                  {detalle && <div className="text-muted-foreground first-letter:uppercase">{detalle}</div>}
                  {ayuda && <div className="text-muted-foreground">{ayuda}</div>}
                </div>
                {edicion && !ayuda ? (
                  <Select
                    value={r.estado}
                    disabled={edicion.guardando}
                    onValueChange={(estado) => estado && edicion.onCambiar(r.id, estado as EstadoRequisito)}
                  >
                    <SelectTrigger aria-label={`Estado de ${nombre}`} className="w-32 flex-none bg-card">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent position="popper">
                      {Object.entries(NOMBRE_ESTADO).map(([estado, texto]) => (
                        <SelectItem key={estado} value={estado} className="min-h-8">{texto}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                ) : (
                  <InsigniaEstado estado={r.estado} />
                )}
              </li>
            )
          })}
        </ul>
      )}
      {edicion?.error && <p role="alert" className="mt-2.5 text-xs text-destructive">{edicion.error}</p>}
      {(!edicion || edicion.revision === 'asesor') && (
        <p className="mt-3.5 border-t pt-3 text-xs leading-normal text-muted-foreground">
          Por seguridad, la aplicación no muestra cuánto pesa cada dato en la evaluación.
        </p>
      )}
    </Tarjeta>
  )
}
