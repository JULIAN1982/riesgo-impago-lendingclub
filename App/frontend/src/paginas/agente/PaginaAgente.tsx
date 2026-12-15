import { useState } from 'react'
import { useLocation, useNavigate } from 'react-router'
import { useAbrirSolicitud, useAjustesAngel, usePolitica } from '@/api/consultas'
import { useSesion } from '@/api/sesion'
import type { AccesoSolicitud, ConversacionAbierta, SolicitudEvaluada } from '@/api/tipos'
import { SIN_DATO } from '@/lib/textos'
import { Chat } from './Chat'
import { Emblema, type Dato } from './Emblema'
import { useCharla } from './useCharla'
import { VincularSolicitud } from './VincularSolicitud'

function crearLeyenda(solicitud: SolicitudEvaluada | undefined, bandas: number | undefined): Dato[] {
  const datos: Dato[] = [{ nombre: 'Cuotas del plan', cantidad: 36, color: '#ffd23f' }]
  if (bandas) datos.push({ nombre: 'Bandas de riesgo', cantidad: bandas, color: '#f2b866' })
  if (solicitud) {
    const pendientes = solicitud.requisitos.filter((r) => r.estado !== 'completo').length
    datos.push(
      { nombre: 'Requisitos', cantidad: solicitud.requisitos.length, color: '#e8a25a' },
      { nombre: 'Requisitos pendientes', cantidad: pendientes, color: '#a1a1aa' },
    )
  }
  return datos
}

function SolicitudVinculada({ solicitud: s, onQuitar }: { solicitud: SolicitudEvaluada; onQuitar: () => void }) {
  return (
    <div className="flex items-start justify-between gap-3 border-b border-[#3f3f46] px-[18px] py-3 text-[13px] text-[#d4d4d8]">
      <div className="min-w-0 wrap-anywhere">
        <p className="font-medium text-white">{s.cliente_nombre ?? SIN_DATO}</p>
        <p>Identificación: {s.cliente_identificacion ?? SIN_DATO} · Solicitud n.º {s.id}</p>
      </div>
      <button type="button" onClick={onQuitar} className="min-h-8 shrink-0 rounded-lg px-2.5 text-[12.5px] text-[#f2c48d] hover:bg-[#3f3f46]">
        Cambiar
      </button>
    </div>
  )
}

interface PropsVentana {
  acceso: AccesoSolicitud | null
  abierta?: ConversacionAbierta
  retomar: boolean
  buscando: boolean
  error?: string
  onAcceso: (acceso: AccesoSolicitud | null) => void
  onNueva: () => void
}

function Ventana({ acceso, abierta, retomar, buscando, error, onAcceso, onNueva }: PropsVentana) {
  const ajustes = useAjustesAngel()
  const politica = usePolitica()
  const charla = useCharla(abierta ? acceso : null, {
    conversacionId: (retomar && abierta?.conversacion_id) || null,
    mensajes: (retomar && abierta?.mensajes) || [],
  })
  const estado = ajustes.data?.disponible === false ? 'no_disponible' : charla.respuesta !== null ? 'respondiendo' : 'listo'
  return (
    <div className="mx-auto flex w-full max-w-[1180px] flex-wrap overflow-hidden rounded-2xl border border-[#3f3f46] bg-[#18181b] shadow-[0_20px_50px_rgba(15,23,42,.18)]">
      <Emblema estado={estado} leyenda={crearLeyenda(abierta?.solicitud, politica.data?.bandas.length)} />
      <Chat
        charla={charla}
        ajustes={ajustes.data}
        decision={abierta?.solicitud.decision}
        onNueva={onNueva}
        encabezado={
          abierta ? (
            <SolicitudVinculada solicitud={abierta.solicitud} onQuitar={() => onAcceso(null)} />
          ) : (
            <VincularSolicitud buscando={buscando} error={error} onVincular={onAcceso} />
          )
        }
      />
    </div>
  )
}

export function PaginaAgente() {
  // La solicitud queda en el historial del navegador: se conserva al recargar y no aparece en la dirección
  const guardado = useLocation().state as AccesoSolicitud | null
  // Abierta desde Evaluar o Historial va sin identificación: se ve solo mientras dure la sesión
  const haySesion = Boolean(useSesion().data?.rol)
  const acceso = guardado?.identificacion || haySesion ? guardado : null
  const navegar = useNavigate()
  const apertura = useAbrirSolicitud(acceso)
  const [nuevas, setNuevas] = useState(0) // conversaciones iniciadas con el botón

  const cambiarAcceso = (nuevo: AccesoSolicitud | null) => {
    setNuevas(0)
    void navegar('/agente', { replace: true, state: nuevo })
    if (nuevo && JSON.stringify(nuevo) === JSON.stringify(acceso)) void apertura.refetch()
  }

  return (
    <>
      <div className="pt-5 text-center">
        <p className="font-codigo text-[11px] tracking-[0.3em] text-muted-foreground">ASISTENTE DE CRÉDITO</p>
        <h1 className="mt-3 mb-2 font-titulo text-[32px] leading-[1.1] font-semibold sm:text-[44px]">
          Conoce a{' '}
          <span className="bg-linear-to-r from-[#c98a4b] to-[#8a5a33] bg-clip-text text-transparent">ÁNGEL</span>, tu guía de crédito
        </h1>
        <p className="mx-auto max-w-[620px] text-[15px] leading-[1.55] text-[#3f3f46]">
          Te explica el estado de tu solicitud, lo que falta para completarla y cómo queda tu plan de pagos.
        </p>
      </div>
      <Ventana
        key={`${apertura.data?.solicitud.id ?? 'general'}-${nuevas}`}
        acceso={acceso}
        abierta={apertura.data}
        retomar={nuevas === 0}
        buscando={apertura.isFetching}
        error={apertura.error?.message}
        onAcceso={cambiarAcceso}
        onNueva={() => setNuevas(nuevas + 1)}
      />
      <p className="text-center text-xs text-muted-foreground">
        ÁNGEL no revela cómo influye cada dato en la evaluación ni aprueba créditos: la decisión sigue la política y, en revisión, a un analista.
      </p>
    </>
  )
}
