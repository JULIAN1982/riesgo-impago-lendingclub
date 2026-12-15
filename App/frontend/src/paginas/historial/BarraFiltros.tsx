import { FileSpreadsheet } from 'lucide-react'
import { useId } from 'react'
import { useExportarHistorial } from '@/api/consultas'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { NOMBRE_MODO } from '@/lib/textos'
import { FECHA_MAXIMA, FECHA_MINIMA, SIN_FILTROS, fechasInvertidas, paraApi, type Filtros } from './filtros'

const ETIQUETA = 'flex min-w-0 flex-col gap-1 text-xs text-muted-foreground'
const CONTROL = 'h-10 bg-card px-3 text-sm text-foreground data-[size=default]:h-10'
const TODO = 'todo' // la lista no admite una opción con valor vacío

interface ListaProps {
  etiqueta: string
  todo: string
  valor: string
  opciones: [valor: string, texto: string][]
  onCambiar: (valor: string) => void
}

function Lista({ etiqueta, todo, valor, opciones, onCambiar }: ListaProps) {
  const id = useId()
  return (
    <div className={ETIQUETA}>
      <label htmlFor={id}>{etiqueta}</label>
      <Select value={valor || TODO} onValueChange={(v) => v && onCambiar(v === TODO ? '' : v)}>
        <SelectTrigger id={id} className={`${CONTROL} w-full`}>
          <SelectValue />
        </SelectTrigger>
        <SelectContent position="popper">
          {[[TODO, todo], ...opciones].map(([v, texto]) => (
            <SelectItem key={v} value={v} className="min-h-8">{texto}</SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  )
}

const iguales = (valores: string[]) => valores.map((v): [string, string] => [v, v])

export function BarraFiltros({ filtros, onCambiar }: { filtros: Filtros; onCambiar: (filtros: Filtros) => void }) {
  const exportar = useExportarHistorial()
  const cambiar = (campo: keyof Filtros) => (valor: string) => onCambiar({ ...filtros, [campo]: valor } as Filtros)
  const limites = { type: 'date', min: FECHA_MINIMA, max: FECHA_MAXIMA }
  const hayFiltros = Object.values(filtros).some((v) => v !== '')

  return (
    <div className="flex flex-col gap-2.5">
      <div className="flex flex-wrap items-end gap-2.5">
        <label className={`${ETIQUETA} flex-[1_1_260px]`}>
          Buscar
          <Input
            type="search"
            maxLength={100}
            value={filtros.busqueda}
            onChange={(e) => cambiar('busqueda')(e.target.value)}
            placeholder="Nombre, identificación, propósito, subgrado o número"
            className={CONTROL}
          />
        </label>
        <Button
          type="button"
          variant="outline"
          disabled={exportar.isPending}
          onClick={() => exportar.mutate(paraApi(filtros))}
          className="h-10 border-input bg-card px-4 font-normal"
        >
          <FileSpreadsheet aria-hidden="true" />
          {exportar.isPending ? 'Exportando…' : 'Exportar Excel'}
        </Button>
      </div>
      <div className="grid grid-cols-2 items-end gap-2.5 sm:grid-cols-3 lg:grid-cols-[repeat(5,minmax(0,1fr))_auto]">
        <label className={ETIQUETA}>
          Desde
          <Input {...limites} value={filtros.desde} onChange={(e) => cambiar('desde')(e.target.value)} className={CONTROL} />
        </label>
        <label className={ETIQUETA}>
          Hasta
          <Input {...limites} value={filtros.hasta} onChange={(e) => cambiar('hasta')(e.target.value)} className={CONTROL} />
        </label>
        <Lista etiqueta="Modo" todo="Todos" valor={filtros.modo} opciones={Object.entries(NOMBRE_MODO)} onCambiar={cambiar('modo')} />
        <Lista
          etiqueta="Decisión"
          todo="Todas"
          valor={filtros.decision}
          opciones={iguales(['Aprobar', 'Revisar', 'Rechazar'])}
          onCambiar={cambiar('decision')}
        />
        <Lista etiqueta="Banda" todo="Todas" valor={filtros.banda} opciones={iguales([...'ABCDE'])} onCambiar={cambiar('banda')} />
        <Button
          type="button"
          variant="ghost"
          disabled={!hayFiltros}
          onClick={() => onCambiar(SIN_FILTROS)}
          className="h-10 px-3 font-normal text-muted-foreground"
        >
          Limpiar filtros
        </Button>
      </div>
      {fechasInvertidas(filtros) && (
        <p role="alert" className="text-xs text-destructive">La fecha «Desde» es posterior a la fecha «Hasta».</p>
      )}
      {exportar.error && <p role="alert" className="text-xs text-destructive">{exportar.error.message}</p>}
    </div>
  )
}
