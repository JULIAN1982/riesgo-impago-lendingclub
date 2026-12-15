import { useRef, type ReactNode } from 'react'
import { Link } from 'react-router'
import { useCambiarRequisito, useFormulario, usePolitica, useSolicitud } from '@/api/consultas'
import { useSesion } from '@/api/sesion'
import type { Formulario, SolicitudDetalle } from '@/api/tipos'
import { DescargaDocumento } from '@/components/comunes/DescargaDocumento'
import { EnlaceAngel } from '@/components/comunes/EnlaceAngel'
import { PanelResultado } from '@/components/comunes/PanelResultado'
import { QueFalta } from '@/components/comunes/QueFalta'
import { Tarjeta } from '@/components/comunes/Tarjeta'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle } from '@/components/ui/sheet'
import { dinero, fechaHora } from '@/lib/formato'
import { NOMBRE_MODO, SIN_DATO } from '@/lib/textos'
import { camposDelModo, nombreDeCampo, prepararCampos, valoresDeCaso } from '@/paginas/evaluar/formulario/modelo'

function Dato({ nombre, nombreEn, children }: { nombre: string; nombreEn?: string; children: ReactNode }) {
  return (
    <div className="min-w-0">
      <dt className="text-xs text-muted-foreground">
        {nombre}
        {nombreEn && <span lang="en" className="block text-[11px]">{nombreEn}</span>}
      </dt>
      <dd className="mt-0.5 text-[13px] font-medium break-words">{children}</dd>
    </div>
  )
}

/** Lo que se ingresó en el formulario, sin decir cuánto pesa cada dato. */
function DatosIngresados({ solicitud: s, formulario }: { solicitud: SolicitudDetalle; formulario: Formulario }) {
  const campos = camposDelModo(prepararCampos(formulario.campos), s.modo).filter((c) => c.tipo !== 'casilla' && c.tipo !== 'texto')
  const cliente = { identificacion: '', nombre: '', autorizacion_datos: false }
  const valores = valoresDeCaso(campos, { id: '', cliente, monto: s.monto, tasa: s.tasa, datos: s.entrada })
  return (
    <Tarjeta aria-labelledby="titulo-ingresados">
      <h2 id="titulo-ingresados" className="mb-3.5 text-base font-semibold">Datos ingresados</h2>
      <dl className="grid grid-cols-2 items-end gap-x-4 gap-y-3">
        {campos.map((c) => {
          const valor = valores[c.clave]
          const opcion = formulario.opciones[c.clave]?.find((o) => o.valor === valor)
          return (
            <Dato key={c.clave} nombre={nombreDeCampo(c, s.modo)} nombreEn={c.nombre_en}>
              {opcion?.nombre_es ?? (valor || 'Sin dato')}
            </Dato>
          )
        })}
      </dl>
    </Tarjeta>
  )
}

function Contenido({ solicitud: s, onVistaAnalista }: { solicitud: SolicitudDetalle; onVistaAnalista: () => void }) {
  const esAnalista = useSesion().data?.rol === 'analista'
  const politica = usePolitica()
  const formulario = useFormulario()
  const cambiar = useCambiarRequisito(s.id)
  const error = politica.error ?? formulario.error
  return (
    <>
      {esAnalista && (
        <Button asChild className="h-11 shrink-0 font-semibold">
          <Link to={`/analista/solicitudes/${s.id}`} onClick={onVistaAnalista}>Vista del analista</Link>
        </Button>
      )}
      <Tarjeta aria-labelledby="titulo-datos-cliente">
        <h2 id="titulo-datos-cliente" className="mb-3.5 text-base font-semibold">Datos del cliente</h2>
        <dl className="grid grid-cols-2 gap-x-4 gap-y-3">
          <Dato nombre="Nombre completo">{s.cliente_nombre ?? SIN_DATO}</Dato>
          <Dato nombre="Número de identificación">{s.cliente_identificacion ?? SIN_DATO}</Dato>
          <div className="col-span-2">
            <Dato nombre="Fecha de autorización del tratamiento de datos (Ley 1581 de 2012)">
              {s.fecha_autorizacion ? fechaHora(s.fecha_autorizacion) : SIN_DATO}
            </Dato>
          </div>
        </dl>
      </Tarjeta>
      {error && <p role="alert" className="text-sm text-destructive">{error.message}</p>}
      {politica.data && <PanelResultado resultado={s} politica={politica.data} />}
      <QueFalta
        mensaje={s.mensaje}
        requisitos={s.requisitos}
        edicion={{
          revision: esAnalista ? 'analista' : 'asesor',
          guardando: cambiar.isPending,
          error: cambiar.error?.message,
          onCambiar: (requisitoId, estado) => cambiar.mutate({ requisitoId, estado }),
        }}
      />
      <Tarjeta aria-labelledby="titulo-documento">
        <h2 id="titulo-documento" className="text-base font-semibold">Plan de pagos</h2>
        <p className="mt-1 mb-3.5 text-[13px] text-muted-foreground">Cuota mensual de {dinero(s.cuota)} a 36 meses.</p>
        <DescargaDocumento solicitudId={s.id} />
      </Tarjeta>
      <Button asChild variant="outline" className="h-11 shrink-0 border-input bg-card">
        <EnlaceAngel solicitud={s}>Habla con ÁNGEL sobre esta solicitud</EnlaceAngel>
      </Button>
      {formulario.data && <DatosIngresados solicitud={s} formulario={formulario.data} />}
    </>
  )
}

interface Props {
  id: number | null
  onCerrar: () => void
  /** Antes de ir a la vista del analista. */
  onVistaAnalista: () => void
}

/** Panel lateral con una solicitud; la tabla conserva sus filtros y su página. */
export function DetalleSolicitud({ id, onCerrar, onVistaAnalista }: Props) {
  const solicitud = useSolicitud(id)
  const focoAnterior = useRef<Element | null>(null)
  const s = solicitud.data
  return (
    <Sheet open={id !== null} onOpenChange={(abierto) => !abierto && onCerrar()}>
      <SheetContent
        onOpenAutoFocus={() => (focoAnterior.current = document.activeElement)}
        onCloseAutoFocus={(e) => {
          // Al cerrar, el teclado sigue en la fila que se abrió
          e.preventDefault()
          if (focoAnterior.current instanceof HTMLElement) focoAnterior.current.focus()
        }}
        className="gap-0 bg-background data-[side=right]:w-full data-[side=right]:sm:max-w-[560px]"
      >
        <SheetHeader className="border-b bg-card px-5 py-4 pr-12">
          <SheetTitle className="text-lg font-semibold">Solicitud n.º {id}</SheetTitle>
          <SheetDescription className="text-[13px]">
            {s ? `${fechaHora(s.fecha)} · ${NOMBRE_MODO[s.modo]}` : 'Detalle de la solicitud'}
          </SheetDescription>
        </SheetHeader>
        <div className="flex flex-1 flex-col gap-4 overflow-y-auto p-5">
          {s && <Contenido key={s.id} solicitud={s} onVistaAnalista={onVistaAnalista} />}
          {id !== null && solicitud.isPending && <p role="status" className="text-muted-foreground">Cargando solicitud…</p>}
          {solicitud.error && !s && (
            <div role="alert">
              <p>{solicitud.error.message}</p>
              <Button variant="outline" className="mt-3 h-10 px-4" onClick={() => void solicitud.refetch()}>Reintentar</Button>
            </div>
          )}
        </div>
      </SheetContent>
    </Sheet>
  )
}
