/** Cálculos de la vista del analista. Los efectos están en logit calibrado, que sí se pueden sumar. */
import type { ContribucionShap, Formulario } from '@/api/tipos'
import { numero, porcentaje } from '@/lib/formato'

export const CONCEPTOS_VISIBLES = 10

export interface Fila {
  clave: string
  nombre: string
  nombreEn?: string
  valor: string
  efecto: number
}

export const sumaDeEfectos = (contribuciones: ContribucionShap[]) => contribuciones.reduce((s, c) => s + c.contribucion, 0)

export const aProbabilidad = (logit: number) => 1 / (1 + Math.exp(-logit))

const PROPORCIONES = ['installment_to_income', 'revol_bal_to_income']

function escribirValor({ variable, valor }: ContribucionShap, opciones: Formulario['opciones']): string {
  if (valor === null) return 'Sin dato'
  if (typeof valor === 'string') return opciones[variable]?.find((o) => o.valor === valor)?.nombre_es ?? valor
  return PROPORCIONES.includes(variable) ? porcentaje(valor) : numero(Math.round(valor * 100) / 100)
}

/** El servidor las entrega de mayor a menor efecto; las que no se ven van sumadas en «Otros». */
export function prepararFilas(contribuciones: ContribucionShap[], opciones: Formulario['opciones'], todas: boolean): Fila[] {
  const visibles = todas ? contribuciones : contribuciones.slice(0, CONCEPTOS_VISIBLES)
  const resto = contribuciones.slice(visibles.length)
  const filas: Fila[] = visibles.map((c) => ({
    clave: c.variable,
    nombre: c.nombre_es,
    nombreEn: c.nombre_en,
    valor: escribirValor(c, opciones),
    efecto: c.contribucion,
  }))
  if (resto.length > 0) {
    filas.push({ clave: 'otros', nombre: 'Otros', valor: `${resto.length} conceptos`, efecto: sumaDeEfectos(resto) })
  }
  return filas
}

/** La escala no cambia al ver todos los conceptos: las barras conservan su largo. */
export const efectoMaximo = (contribuciones: ContribucionShap[]) =>
  Math.max(...contribuciones.map((c) => Math.abs(c.contribucion)), Math.abs(sumaDeEfectos(contribuciones.slice(CONCEPTOS_VISIBLES))))
