import type { Banda, Decision, FiltrosHistorial, Modo } from '@/api/tipos'

export interface Filtros {
  busqueda: string
  desde: string // AAAA-MM-DD, incluido
  hasta: string // AAAA-MM-DD, incluido
  modo: Modo | ''
  decision: Decision | ''
  banda: Banda | ''
}

export const SIN_FILTROS: Filtros = { busqueda: '', desde: '', hasta: '', modo: '', decision: '', banda: '' }
export const FECHA_MINIMA = '2000-01-01'
export const FECHA_MAXIMA = '2099-12-30'

/** Mientras se escribe el año, el navegador entrega fechas como 0002-12-01. */
const esFecha = (texto: string) => texto >= FECHA_MINIMA && texto <= FECHA_MAXIMA

function diaSiguiente(dia: string): string {
  const fecha = new Date(`${dia}T00:00:00Z`)
  fecha.setUTCDate(fecha.getUTCDate() + 1)
  return fecha.toISOString().slice(0, 10)
}

/** Filtros para la API. Los días son de Colombia y la API recibe "hasta" sin incluirlo. */
export function paraApi(f: Filtros): FiltrosHistorial {
  const filtros: FiltrosHistorial = {}
  if (f.busqueda.trim()) filtros.busqueda = f.busqueda.trim()
  if (esFecha(f.desde)) filtros.desde = `${f.desde}T00:00:00-05:00`
  if (esFecha(f.hasta)) filtros.hasta = `${diaSiguiente(f.hasta)}T00:00:00-05:00`
  if (f.modo) filtros.modo = f.modo
  if (f.decision) filtros.decision = f.decision
  if (f.banda) filtros.banda = f.banda
  return filtros
}

export const fechasInvertidas = (f: Filtros) => esFecha(f.desde) && esFecha(f.hasta) && f.desde > f.hasta
