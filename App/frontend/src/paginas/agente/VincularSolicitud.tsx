import { useId, useState, type FormEvent } from 'react'
import type { AccesoSolicitud } from '@/api/tipos'

const CAMPO = 'h-10 w-full rounded-lg border border-[#52525b] bg-[#18181b] px-3 text-sm text-[#f4f4f5]'

interface Props {
  buscando: boolean
  error?: string
  onVincular: (acceso: AccesoSolicitud) => void
}

/** El número y la identificación los comprueba el servidor: no pasan por el chat. */
export function VincularSolicitud({ buscando, error, onVincular }: Props) {
  const id = useId()
  const [abierto, setAbierto] = useState(error !== undefined)
  const [numero, setNumero] = useState('')
  const [identificacion, setIdentificacion] = useState('')
  const completo = /^\d{1,9}$/.test(numero.trim()) && Number(numero) > 0 && identificacion.trim() !== ''

  const enviar = (e: FormEvent) => {
    e.preventDefault()
    if (completo) onVincular({ solicitud_id: Number(numero), identificacion: identificacion.trim() })
  }

  return (
    <div className="border-b border-[#3f3f46] px-[18px] py-3 text-[13px] text-[#d4d4d8]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p>{buscando ? 'Buscando la solicitud…' : 'Sin solicitud vinculada: respondo sobre la política y simulaciones.'}</p>
        <button
          type="button"
          aria-expanded={abierto}
          aria-controls={id}
          onClick={() => setAbierto(!abierto)}
          className="min-h-8 rounded-lg border border-[#52525b] px-3 text-[12.5px] font-medium text-[#f2c48d] hover:bg-[#3f3f46]"
        >
          Consultar mi solicitud
        </button>
      </div>
      {abierto && (
        <form id={id} onSubmit={enviar} className="mt-3 grid grid-cols-2 items-end gap-2.5">
          <label>
            <span className="mb-1 block text-xs">Número de solicitud</span>
            <input inputMode="numeric" autoComplete="off" maxLength={9} value={numero} onChange={(e) => setNumero(e.target.value)} className={CAMPO} />
          </label>
          <label>
            <span className="mb-1 block text-xs">Número de identificación</span>
            <input autoComplete="off" maxLength={20} value={identificacion} onChange={(e) => setIdentificacion(e.target.value)} className={CAMPO} />
          </label>
          <button
            type="submit"
            disabled={!completo || buscando}
            className="col-span-2 h-10 rounded-lg bg-dorado text-sm font-semibold text-[#18181b] hover:bg-dorado/90 disabled:opacity-50"
          >
            {buscando ? 'Buscando…' : 'Vincular solicitud'}
          </button>
        </form>
      )}
      {error && <p role="alert" className="mt-2 text-[#fca5a5]">{error}</p>}
    </div>
  )
}
