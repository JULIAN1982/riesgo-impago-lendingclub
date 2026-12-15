import { ArrowLeft } from 'lucide-react'
import { Link, useParams } from 'react-router'
import { useCambiarRequisito, useExplicacion, useFormulario, usePolitica, useSolicitud } from '@/api/consultas'
import { useSesion } from '@/api/sesion'
import type { SolicitudDetalle } from '@/api/tipos'
import { PanelResultado } from '@/components/comunes/PanelResultado'
import { QueFalta } from '@/components/comunes/QueFalta'
import { Tarjeta } from '@/components/comunes/Tarjeta'
import { Button } from '@/components/ui/button'
import { fechaHora } from '@/lib/formato'
import { MENSAJE_ANALISTA, NOMBRE_MODO, SIN_DATO } from '@/lib/textos'
import { VOLVER } from '@/paginas/historial/vista'
import { TablaEfectos } from './TablaEfectos'

function Aviso({ texto, onReintentar }: { texto: string; onReintentar?: () => void }) {
  return (
    <Tarjeta role="alert">
      <p className="text-sm">{texto}</p>
      {onReintentar && <Button variant="outline" className="mt-3 h-10 px-4" onClick={onReintentar}>Reintentar</Button>}
    </Tarjeta>
  )
}

/** Vista interna: explica la PD. Quien la protege es el servidor, que exige la sesión del analista. */
export function PaginaAnalista() {
  const { id: texto = '' } = useParams()
  const rol = useSesion().data?.rol
  const id = /^[1-9]\d{0,8}$/.test(texto) ? Number(texto) : null
  return (
    <>
      <Link to="/historial" state={VOLVER} className="flex w-fit items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground">
        <ArrowLeft aria-hidden="true" className="size-4" />
        Volver al historial
      </Link>
      {rol !== 'analista' && <Aviso texto="Esta vista es solo para el analista." />}
      {rol === 'analista' && (id === null ? <Aviso texto="La solicitud no existe" /> : <Vista key={id} id={id} />)}
    </>
  )
}

function Vista({ id }: { id: number }) {
  const solicitud = useSolicitud(id)
  const s = solicitud.data
  if (s) return <Contenido solicitud={s} />
  if (solicitud.error) return <Aviso texto={solicitud.error.message} onReintentar={() => void solicitud.refetch()} />
  return <p role="status" className="text-sm text-muted-foreground">Cargando solicitud…</p>
}

function Contenido({ solicitud: s }: { solicitud: SolicitudDetalle }) {
  const explicacion = useExplicacion(s.id)
  const formulario = useFormulario()
  const politica = usePolitica()
  const cambiar = useCambiarRequisito(s.id)
  const error = explicacion.error ?? formulario.error

  return (
    <>
      <div>
        <h1 className="text-2xl font-bold">Vista del analista · Solicitud n.º {s.id}</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          {s.cliente_nombre ?? SIN_DATO} · Identificación {s.cliente_identificacion ?? SIN_DATO} · {fechaHora(s.fecha)} · {NOMBRE_MODO[s.modo]}
        </p>
        <p className="mt-1 text-sm font-medium">Información interna: no la compartas con el solicitante.</p>
      </div>
      <div className="flex flex-wrap items-start gap-5">
        <div className="min-w-0 flex-[999_1_560px]">
          {error && (
            <Aviso
              texto={error.message}
              onReintentar={() => {
                if (explicacion.error) void explicacion.refetch()
                if (formulario.error) void formulario.refetch()
              }}
            />
          )}
          {!error && explicacion.data && formulario.data && (
            <TablaEfectos explicacion={explicacion.data} opciones={formulario.data.opciones} />
          )}
          {!error && !(explicacion.data && formulario.data) && (
            <p role="status" className="text-sm text-muted-foreground">Cargando explicación…</p>
          )}
        </div>
        <aside aria-label="Resultado y requisitos" className="flex min-w-0 flex-[1_1_360px] flex-col gap-4">
          {politica.data && <PanelResultado resultado={s} politica={politica.data} />}
          {politica.error && <Aviso texto={politica.error.message} onReintentar={() => void politica.refetch()} />}
          <QueFalta
            mensaje={MENSAJE_ANALISTA[s.decision]}
            requisitos={s.requisitos}
            edicion={{
              revision: 'editable',
              guardando: cambiar.isPending,
              error: cambiar.error?.message,
              onCambiar: (requisitoId, estado) => cambiar.mutate({ requisitoId, estado }),
            }}
          />
        </aside>
      </div>
    </>
  )
}
