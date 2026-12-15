import { useEffect, useRef, useState } from 'react'
import { preguntarAngel } from '@/api/angel'
import type { AccesoSolicitud, MensajeAngel } from '@/api/tipos'

interface Inicio {
  conversacionId: string | null
  mensajes: MensajeAngel[]
}

/** Conversación en pantalla. Si una pregunta falla, se quita: el servidor tampoco la guarda. */
export function useCharla(acceso: AccesoSolicitud | null, inicio: Inicio) {
  const [mensajes, setMensajes] = useState(inicio.mensajes)
  const [respuesta, setRespuesta] = useState<string | null>(null) // null: no está respondiendo
  const [error, setError] = useState<string | null>(null)
  const conversacion = useRef(inicio.conversacionId)
  const envio = useRef<AbortController | null>(null)

  useEffect(() => () => envio.current?.abort(), [])

  const preguntar = async (texto: string): Promise<boolean> => {
    const control = new AbortController()
    envio.current = control
    const anteriores = mensajes
    const conPregunta: MensajeAngel[] = [...anteriores, { rol: 'usuario', contenido: texto }]
    setMensajes(conPregunta)
    setRespuesta('')
    setError(null)
    let completa = ''
    try {
      conversacion.current = await preguntarAngel(
        { mensaje: texto, conversacion_id: conversacion.current, solicitud: conversacion.current ? null : acceso },
        (parte) => {
          completa += parte
          if (!control.signal.aborted) setRespuesta(completa)
        },
        control.signal,
      )
      if (control.signal.aborted) return false
      setMensajes([...conPregunta, { rol: 'angel', contenido: completa }])
      return true
    } catch (e) {
      if (control.signal.aborted) return false
      setMensajes(anteriores)
      setError((e as Error).message)
      return false
    } finally {
      if (!control.signal.aborted) setRespuesta(null)
    }
  }

  return { mensajes, respuesta, error, preguntar }
}
