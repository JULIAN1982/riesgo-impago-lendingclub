import { ErrorApi, conCuerpo, solicitar } from './cliente'
import type { AccesoSolicitud } from './tipos'

interface Pregunta {
  mensaje: string
  conversacion_id: string | null
  solicitud: AccesoSolicitud | null
}

const INTERRUMPIDA = 'La respuesta se interrumpió. Intenta de nuevo.'

/** Envía una pregunta y entrega la respuesta por partes. Devuelve el identificador de la conversación. */
export async function preguntarAngel(pregunta: Pregunta, onTexto: (parte: string) => void, signal: AbortSignal): Promise<string> {
  const respuesta = await solicitar('/agente', { ...conCuerpo('POST', pregunta), signal })
  const lector = respuesta.body!.pipeThrough(new TextDecoderStream()).getReader()
  let pendiente = ''
  for (;;) {
    const { done, value } = await lector.read().catch(() => {
      throw new ErrorApi(INTERRUMPIDA)
    })
    if (done) throw new ErrorApi(INTERRUMPIDA) // terminó sin «fin» ni «error»
    const eventos = (pendiente + value).split('\n\n')
    pendiente = eventos.pop()! // el último puede llegar a medias
    for (const evento of eventos) {
      const [nombre, datos] = evento.split('\n').map((linea) => linea.slice(linea.indexOf(': ') + 2))
      const contenido = JSON.parse(datos)
      if (nombre === 'texto') onTexto(contenido.texto)
      if (nombre === 'error') throw new ErrorApi(contenido.mensaje)
      if (nombre === 'fin') return contenido.conversacion_id
    }
  }
}
