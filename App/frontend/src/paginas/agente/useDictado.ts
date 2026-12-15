import { useEffect, useRef, useState } from 'react'

/** Lo que se usa de la API de voz del navegador, que aún no es igual en todos. */
export interface Reconocimiento {
  lang: string
  continuous: boolean
  interimResults: boolean
  onresult: ((evento: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null
  onerror: ((evento: { error: string }) => void) | null
  onend: (() => void) | null
  start(): void
  stop(): void
  abort(): void
}
type Constructor = new () => Reconocimiento

const ERRORES: Record<string, string> = {
  'not-allowed': 'El navegador no tiene permiso para usar el micrófono. Actívalo en los permisos del sitio.',
  'service-not-allowed': 'El navegador no permite el dictado en este sitio.',
  'audio-capture': 'No se encontró un micrófono.',
  'no-speech': 'No se escuchó nada. Intenta de nuevo.',
  network: 'El dictado necesita conexión a internet.',
}

/** Dictado en español de Colombia. Entrega todo lo dicho hasta el momento; no envía nada por su cuenta. */
export function useDictado(onTexto: (dicho: string) => void) {
  const ventana = window as { SpeechRecognition?: Constructor; webkitSpeechRecognition?: Constructor }
  const Voz = ventana.SpeechRecognition ?? ventana.webkitSpeechRecognition
  const actual = useRef<Reconocimiento | null>(null)
  const [escuchando, setEscuchando] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const cancelar = () => {
    const voz = actual.current
    if (!voz) return
    actual.current = null
    voz.onresult = voz.onerror = voz.onend = null // lo que llegue tarde no debe volver al campo
    voz.abort()
    setEscuchando(false)
  }

  useEffect(() => cancelar, [])

  const iniciar = () => {
    if (!Voz) return
    cancelar()
    const voz = new Voz()
    voz.lang = 'es-CO'
    voz.continuous = false // termina sola al hacer una pausa
    voz.interimResults = true
    voz.onresult = ({ results }) => onTexto(Array.from(results, (r) => r[0].transcript).join('').trim())
    voz.onerror = (e) => setError(ERRORES[e.error] ?? 'No se pudo usar el dictado. Puedes escribir tu pregunta.')
    voz.onend = () => {
      actual.current = null
      setEscuchando(false)
    }
    actual.current = voz
    setError(null)
    setEscuchando(true)
    voz.start()
  }

  /** Termina de escuchar y conserva lo dicho. */
  const terminar = () => actual.current?.stop()

  return { disponible: Voz !== undefined, escuchando, error, iniciar, terminar, cancelar }
}
