import { Mic, Send, SquarePen } from 'lucide-react'
import { useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import type { AjustesAngel, Decision } from '@/api/tipos'
import { cn } from '@/lib/utils'
import type { useCharla } from './useCharla'
import { useDictado } from './useDictado'

const SALUDO = 'Hola, soy ÁNGEL. Te acompaño con tu solicitud de crédito y tu plan de pagos. ¿Qué quieres saber?'
const ESTADO = '¿Cuál es el estado de mi solicitud?'
const REVISION = '¿Cómo funciona la revisión?'
const VIGENTE = [ESTADO, '¿Qué me falta?', '¿Cuánto pago cada mes?', 'Simular un abono extra', REVISION]
const SUGERIDAS: Record<Decision, string[]> = {
  Aprobar: VIGENTE,
  Revisar: VIGENTE,
  Rechazar: [ESTADO, '¿Cuándo puedo volver a solicitar?', '¿Cuánto pagaría cada mes?', REVISION],
}
const SIN_SOLICITUD = ['Simular un abono extra', REVISION]

function Burbuja({ rol, children }: { rol: 'usuario' | 'angel'; children: ReactNode }) {
  const esAngel = rol === 'angel'
  return (
    <div
      className={cn(
        'rounded-xl px-[13px] text-[13.5px] leading-[1.55] wrap-anywhere whitespace-pre-line',
        esAngel
          ? 'max-w-[85%] self-start border border-[#52525b] bg-[#3f3f46] py-[11px] text-[#f4f4f5]'
          : 'max-w-[80%] self-end bg-[#e4e4e7] py-2.5 text-[#18181b]',
      )}
    >
      <span className="sr-only">{esAngel ? 'ÁNGEL: ' : 'Tú: '}</span>
      {children}
    </div>
  )
}

interface Props {
  charla: ReturnType<typeof useCharla>
  ajustes?: AjustesAngel
  decision?: Decision // sin valor: no hay una solicitud vinculada
  encabezado: ReactNode
  onNueva: () => void
}

export function Chat({ charla, ajustes, decision, encabezado, onNueva }: Props) {
  const { mensajes, respuesta, error, preguntar } = charla
  const [texto, setTexto] = useState('')
  const lista = useRef<HTMLDivElement>(null)
  const campo = useRef<HTMLInputElement>(null)
  const ocupado = respuesta !== null
  const disponible = ajustes?.disponible !== false
  const maximo = ajustes?.max_caracteres ?? 500
  const antesDeDictar = useRef('')
  const dictado = useDictado((dicho) => setTexto(`${antesDeDictar.current} ${dicho}`.trim().slice(0, maximo)))

  const alternarDictado = () => {
    if (dictado.escuchando) return dictado.terminar()
    antesDeDictar.current = texto.trim()
    dictado.iniciar()
  }

  useEffect(() => {
    if (lista.current) lista.current.scrollTop = lista.current.scrollHeight
  }, [mensajes, respuesta, error])

  const enviar = async (pregunta: string) => {
    if (!pregunta || ocupado || !disponible) return
    dictado.cancelar()
    setTexto('')
    campo.current?.focus()
    // Si falla, la pregunta vuelve al campo para intentarlo de nuevo
    if (!(await preguntar(pregunta))) setTexto((actual) => actual || pregunta)
  }

  const alEnviar = (e: FormEvent) => {
    e.preventDefault()
    void enviar(texto.trim())
  }

  return (
    <section
      aria-label="Conversación con ÁNGEL"
      className="flex min-h-[560px] min-w-0 flex-[1_1_420px] flex-col border-l border-[#3f3f46] bg-[linear-gradient(180deg,#27272a_0%,#18181b_100%)]"
    >
      <header className="flex items-center gap-3 border-b border-[#3f3f46] px-[18px] py-3.5">
        <span aria-hidden="true" className="size-[34px] shrink-0 rounded-full bg-[radial-gradient(circle_at_35%_30%,#ffd8a8,#c47a45_60%,#7a4322)]" />
        <div className="flex-1">
          <h2 className="text-sm font-semibold text-white">ÁNGEL</h2>
          <p className="text-xs text-[#a1a1aa] max-sm:hidden">Asistente de tu solicitud y plan de pagos</p>
        </div>
        <button
          type="button"
          disabled={mensajes.length === 0}
          onClick={onNueva}
          className="inline-flex min-h-8 items-center gap-1.5 rounded-lg px-2.5 text-[12.5px] text-[#d4d4d8] hover:bg-[#3f3f46] disabled:opacity-50 disabled:hover:bg-transparent"
        >
          <SquarePen aria-hidden="true" className="size-4" />
          Nueva conversación
        </button>
      </header>
      {encabezado}

      <div
        ref={lista}
        role="log"
        aria-label="Mensajes"
        aria-busy={ocupado}
        tabIndex={0}
        className="flex h-[380px] flex-auto flex-col gap-3 overflow-y-auto px-[18px] py-4"
      >
        <Burbuja rol="angel">{SALUDO}</Burbuja>
        {mensajes.map((m, i) => <Burbuja key={i} rol={m.rol}>{m.contenido}</Burbuja>)}
        {ocupado && <Burbuja rol="angel">{respuesta.trim() || 'Escribiendo…'}</Burbuja>}
        {error && <p role="alert" className="text-[13px] text-[#fca5a5]">{error}</p>}
      </div>

      <div className="flex flex-wrap gap-2 px-[18px] pt-2.5 pb-1">
        {(decision ? SUGERIDAS[decision] : SIN_SOLICITUD).map((sugerida) => (
          <button
            key={sugerida}
            type="button"
            disabled={ocupado || !disponible}
            onClick={() => void enviar(sugerida)}
            className="min-h-8 rounded-lg border border-[#52525b] bg-[#27272a] px-3 text-[12.5px] text-[#e4e4e7] hover:bg-[#3f3f46] disabled:opacity-50"
          >
            {sugerida}
          </button>
        ))}
      </div>

      <form onSubmit={alEnviar} className="mt-2.5 border-t border-[#3f3f46] px-[18px] pt-3 pb-4">
        <div className="flex gap-2.5">
          <div className="relative flex-1">
            <input
              ref={campo}
              aria-label="Mensaje para ÁNGEL"
              aria-describedby="aviso-datos"
              placeholder={dictado.escuchando ? 'Te escucho…' : 'Pregúntale a ÁNGEL…'}
              autoComplete="off"
              maxLength={maximo}
              disabled={!disponible}
              value={texto}
              onChange={(e) => {
                dictado.cancelar()
                setTexto(e.target.value)
              }}
              className="h-11 w-full rounded-[10px] border border-[#52525b] bg-[#18181b] pr-11 pl-3.5 text-sm text-[#f4f4f5] placeholder:text-[#a1a1aa] disabled:opacity-50"
            />
            {dictado.disponible && (
              <button
                type="button"
                aria-label="Dictar por voz"
                aria-pressed={dictado.escuchando}
                disabled={ocupado || !disponible}
                onClick={alternarDictado}
                className={cn(
                  'absolute top-1.5 right-1.5 flex size-8 items-center justify-center rounded-lg text-[#a1a1aa] hover:bg-[#3f3f46] disabled:opacity-50',
                  dictado.escuchando && 'animate-pulso bg-dorado text-[#18181b] hover:bg-dorado/90 motion-reduce:animate-none',
                )}
              >
                <Mic aria-hidden="true" className="size-4" />
              </button>
            )}
          </div>
          <button
            type="submit"
            aria-label="Enviar mensaje"
            disabled={!texto.trim() || ocupado || !disponible}
            className="flex size-11 items-center justify-center rounded-[10px] border border-[#52525b] bg-[#3f3f46] text-white hover:bg-[#52525b] disabled:opacity-50"
          >
            <Send aria-hidden="true" className="size-[17px]" />
          </button>
        </div>
        <p id="aviso-datos" className="mt-2.5 text-xs text-[#a1a1aa]">
          No escribas datos personales, como nombres, documentos o teléfonos: tus mensajes se procesan en un servicio externo de inteligencia artificial.
          {dictado.disponible && ' Si dictas, la voz la procesa tu navegador, que puede enviarla a su propio servicio.'}
          {texto.length > maximo * 0.8 && ` ${texto.length} de ${maximo} caracteres.`}
        </p>
        <p role="status" className="sr-only">{dictado.escuchando ? 'Escuchando' : ''}</p>
        {dictado.error && <p role="alert" className="mt-2 text-[13px] text-[#fca5a5]">{dictado.error}</p>}
        {!disponible && (
          <p role="alert" className="mt-2 text-[13px] text-[#fca5a5]">
            ÁNGEL no está disponible en este momento. El resto de la aplicación funciona con normalidad.
          </p>
        )}
      </form>
    </section>
  )
}
