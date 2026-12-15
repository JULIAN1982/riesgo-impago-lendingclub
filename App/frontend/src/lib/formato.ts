/** Números con formato de Colombia: 12.000 · 11,5 % · $395,71 */

function formatear(valor: number, minimo: number, maximo: number): string {
  return new Intl.NumberFormat('es-CO', {
    minimumFractionDigits: minimo,
    maximumFractionDigits: maximo,
    useGrouping: 'always',
  }).format(valor)
}

/** Para los campos del formulario: sin ceros de relleno. */
export const numero = (valor: number) => formatear(valor, 0, 6)

export const dinero = (valor: number) => `$${formatear(valor, 2, 2)}`

/** $12.000 si es entero; $12.000,50 si tiene centavos. */
export const dineroCorto = (valor: number) => (Number.isInteger(valor) ? `$${numero(valor)}` : dinero(valor))

const FECHA_HORA = new Intl.DateTimeFormat('es-CO', {
  timeZone: 'America/Bogota',
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
})

/** Fecha ISO en hora de Colombia: 15/12/2026 10:24 */
export const fechaHora = (iso: string) => FECHA_HORA.format(new Date(iso)).replace(',', '')

/** Proporción (0-1) como porcentaje: 0.17 -> 17,0 % */
export const porcentaje = (proporcion: number, decimales = 1) =>
  `${formatear(proporcion * 100, decimales, decimales)} %`

/** Porcentaje con signo: 0.006 -> +0,6 % y -0.006 -> −0,6 % */
export function porcentajeConSigno(proporcion: number): string {
  const texto = porcentaje(Math.abs(proporcion))
  if (texto === porcentaje(0)) return texto
  return `${proporcion < 0 ? '−' : '+'}${texto}`
}

/** Medidas del modelo, con cuatro decimales: 0.70423 -> 0,7042 */
export const medida = (valor: number) => formatear(valor, 4, 4)

/** "2026-12-14" -> 14/12/2026 */
export const dia = (texto: string) => texto.split('-').reverse().join('/')

/** "2007-06" -> junio de 2007 */
export function mes(texto: string): string {
  const fecha = new Date(`${texto}-01T00:00:00Z`)
  return new Intl.DateTimeFormat('es-CO', { month: 'long', year: 'numeric', timeZone: 'UTC' }).format(fecha)
}

/** Efecto en logit: 0.232 -> +0,232 y -0.07 -> −0,070 */
export function puntos(valor: number): string {
  const texto = formatear(Math.abs(valor), 3, 3)
  if (texto === formatear(0, 3, 3)) return texto
  return `${valor < 0 ? '−' : '+'}${texto}`
}

/** Por cuánto multiplica un efecto en logit las posibilidades de impago: 0.232 -> ×1,26 */
export const multiplicador = (logit: number) => `×${formatear(Math.exp(logit), 2, 2)}`

/**
 * Lee lo que escribe el usuario: "12.000" -> 12000, "11,5" -> 11.5, "11.5" -> 11.5.
 * Un punto seguido de grupos de tres cifras es separador de miles. Devuelve null si no es un número.
 */
export function leerNumero(texto: string): number | null {
  const limpio = texto.trim()
  if (/^-?\d{1,3}(\.\d{3})+(,\d+)?$/.test(limpio) || /^-?\d+,\d+$/.test(limpio)) {
    return Number(limpio.replaceAll('.', '').replace(',', '.'))
  }
  return /^-?\d+(\.\d+)?$/.test(limpio) ? Number(limpio) : null
}
