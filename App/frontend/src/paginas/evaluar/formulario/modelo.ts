/** Lógica del formulario: qué campos hay, cómo se validan y cómo se convierten en la petición a la API. */
import { z } from 'zod'
import type { CampoFormulario, CasoEjemplo, DatosCliente, DatosSolicitud, Modo, PeticionEvaluar } from '@/api/tipos'
import { leerNumero, numero } from '@/lib/formato'

/** Todos los valores son texto, tal como se escriben. */
export type Valores = Record<string, string>

export interface Campo extends CampoFormulario {
  clave: string
  tipo: 'texto' | 'numero' | 'entero' | 'lista' | 'casilla'
  avanzado: boolean
}

export const SIN_CONSULTAS = 'sin_consultas'
const MARCADA = 'si'
const LISTAS = ['sub_grade', 'purpose', 'home_ownership']

/** Datos del cliente: no están en la hoja de variables porque no entran al modelo. */
function campoCliente(clave: string, tipo: Campo['tipo'], nombre_es: string, nombre_en: string): Campo {
  return {
    clave, tipo, nombre_es, nombre_en,
    seccion: '0. Datos del cliente', variables: [], origen: 'Cliente', control: '', rango_texto: '',
    rango_min: null, rango_max: null, por_defecto: null, obligatorio: true,
    modos: ['cliente_lc', 'solicitud_nueva'], notas: null, avanzado: false,
  }
}

const CAMPOS_CLIENTE = [
  campoCliente('cliente_identificacion', 'texto', 'Número de identificación', 'Identification number'),
  campoCliente('cliente_nombre', 'texto', 'Nombre completo', 'Full name'),
  campoCliente(
    'autorizacion_datos',
    'casilla',
    'El cliente autorizó el tratamiento de sus datos personales (Ley 1581 de 2012)',
    'The customer authorized the processing of their personal data (Law 1581 of 2012)',
  ),
]

export const SECCIONES = {
  cliente: CAMPOS_CLIENTE.map((c) => c.clave),
  credito: ['loan_amnt', 'int_rate', 'sub_grade', 'purpose'],
  ingresos: ['annual_inc', 'dti', 'home_ownership'],
  perfil: ['fico', 'inq_last_6mths', 'acc_open_past_24mths', 'revol_util', 'revol_bal', 'bc_open_to_buy'],
}

export const SUBGRADOS = [...'ABCDEFG'].flatMap((letra) => [1, 2, 3, 4, 5].map((n) => `${letra}${n}`))

/** Límites de validez (los mismos del backend); el rango P1–P99 solo genera un aviso. */
const MAXIMOS: Record<string, number> = { loan_amnt: 10_000_000, int_rate: 100, percent_bc_gt_75: 100, fico: 850 }
const MINIMOS: Record<string, number> = { fico: 300 }

function tipoDe(campo: CampoFormulario, clave: string): Campo['tipo'] {
  if (clave === SIN_CONSULTAS) return 'casilla'
  if (LISTAS.includes(clave)) return 'lista'
  return campo.control === 'Input entero' || clave === 'fico' ? 'entero' : 'numero'
}

/** Campos que se diligencian, en el orden de la hoja. */
export function prepararCampos(campos: CampoFormulario[]): Campo[] {
  const delModelo = campos
    .filter((c) => c.variables.length > 0 || c.control === 'Checkbox')
    .filter((c) => c.origen.startsWith('Entrada'))
    .map((c) => {
      const clave = c.control === 'Checkbox' ? SIN_CONSULTAS : c.variables.length > 1 ? 'fico' : c.variables[0]
      return { ...c, clave, tipo: tipoDe(c, clave), avanzado: c.seccion.startsWith('4') }
    })
  return [...CAMPOS_CLIENTE, ...delModelo]
}

/** Esenciales vacíos y avanzados con su valor típico. */
export function valoresIniciales(campos: Campo[]): Valores {
  return Object.fromEntries(
    campos.map((c) => [c.clave, c.avanzado && typeof c.por_defecto === 'number' ? numero(c.por_defecto) : '']),
  )
}

export const sinConsultas = (valores: Valores) => valores[SIN_CONSULTAS] === MARCADA
export const marcar = (marcada: boolean) => (marcada ? MARCADA : '')

/** Sin espacios al comienzo, al final ni repetidos. */
const limpiar = (texto: string) => texto.trim().replace(/\s+/g, ' ')

function errorDe(campo: Campo, texto: string): string | null {
  if (campo.clave === 'autorizacion_datos' && texto === '') return 'Sin la autorización del cliente no se puede calcular'
  if (campo.tipo === 'casilla') return null
  if (texto.trim() === '') {
    if (campo.avanzado) return null // el pipeline lo imputa
    return campo.tipo === 'lista' ? 'Selecciona una opción' : 'Completa este campo'
  }
  if (campo.tipo === 'lista') return null
  if (campo.clave === 'cliente_identificacion') {
    return /^[A-Za-z0-9]{5,20}$/.test(texto.trim()) ? null : 'Solo letras y números, sin espacios, de 5 a 20 caracteres'
  }
  if (campo.clave === 'cliente_nombre') {
    const largo = limpiar(texto).length
    return largo >= 3 && largo <= 100 ? null : 'Debe tener entre 3 y 100 caracteres'
  }

  const valor = leerNumero(texto)
  if (valor === null) return 'Escribe un número, por ejemplo 12.000 o 11,5'
  if (campo.tipo === 'entero' && !Number.isInteger(valor)) return 'Debe ser un número entero'
  const minimo = MINIMOS[campo.clave] ?? 0
  if (valor < minimo) return minimo === 0 ? 'No puede ser negativo' : `Debe ser ${numero(minimo)} o más`
  if (valor === 0 && ['loan_amnt', 'int_rate', 'annual_inc'].includes(campo.clave)) return 'Debe ser mayor que 0'
  const maximo = MAXIMOS[campo.clave]
  return maximo !== undefined && valor > maximo ? `Debe ser ${numero(maximo)} o menos` : null
}

export const camposDelModo = (campos: Campo[], modo: Modo) => campos.filter((c) => c.modos.includes(modo))

/** Sin subgrado, la tasa la fija la entidad y de ella se deduce el grado. */
export const esTasaDeLaEntidad = (campo: Campo, modo: Modo) => campo.clave === 'int_rate' && modo === 'solicitud_nueva'
export const nombreDeCampo = (campo: Campo, modo: Modo) =>
  esTasaDeLaEntidad(campo, modo) ? 'Tasa ofrecida por la entidad (%)' : campo.nombre_es

export function crearEsquema(campos: Campo[], modo: Modo) {
  return z.record(z.string(), z.string()).superRefine((valores, ctx) => {
    for (const campo of camposDelModo(campos, modo)) {
      if (campo.clave === 'mths_since_recent_inq' && sinConsultas(valores)) continue
      const mensaje = errorDe(campo, valores[campo.clave] ?? '')
      if (mensaje) ctx.addIssue({ code: 'custom', path: [campo.clave], message: mensaje })
    }
  })
}

/** Aviso (no error) si el número está fuera del rango P1–P99 de los datos. */
export function avisoDeRango(campo: Campo, texto: string): string | null {
  const valor = leerNumero(texto)
  if (valor === null || campo.tipo === 'lista' || campo.tipo === 'texto' || errorDe(campo, texto)) return null
  const fuera = (campo.rango_min !== null && valor < campo.rango_min) || (campo.rango_max !== null && valor > campo.rango_max)
  return fuera ? `Fuera del rango habitual (${campo.rango_texto}). Se puede evaluar igual.` : null
}

/** Monto y tasa si ya son válidos; sirven para pedir la cuota estimada. */
export function leerCredito(valores: Valores): { monto: number; tasa: number } | null {
  const monto = leerNumero(valores.loan_amnt ?? '')
  const tasa = leerNumero(valores.int_rate ?? '')
  if (!monto || !tasa || monto < 0.01 || tasa < 0 || monto > MAXIMOS.loan_amnt || tasa > MAXIMOS.int_rate) return null
  return { monto, tasa }
}

export function crearPeticion(campos: Campo[], modo: Modo, valores: Valores): PeticionEvaluar {
  const datos: DatosSolicitud = {}
  for (const { clave, tipo } of camposDelModo(campos, modo)) {
    const texto = valores[clave] ?? ''
    if (clave === SIN_CONSULTAS || SECCIONES.cliente.includes(clave)) continue
    if (clave === 'fico') {
      // LendingClub usa rangos de 4 puntos: FICO − 2 y FICO + 2, sin salir de la escala 300–850
      const fico = leerNumero(texto)
      datos.fico_range_low = fico === null ? null : Math.max(fico - 2, MINIMOS.fico)
      datos.fico_range_high = fico === null ? null : Math.min(fico + 2, MAXIMOS.fico)
    } else {
      datos[clave] = tipo === 'lista' ? texto || null : leerNumero(texto)
    }
  }
  if (sinConsultas(valores)) datos.mths_since_recent_inq = null
  const { loan_amnt, int_rate, ...resto } = datos
  const cliente: DatosCliente = {
    identificacion: (valores.cliente_identificacion ?? '').trim(),
    nombre: limpiar(valores.cliente_nombre ?? ''),
    autorizacion_datos: valores.autorizacion_datos === MARCADA,
  }
  return { cliente, modo, monto: Number(loan_amnt), tasa: Number(int_rate), datos: resto }
}

export function valoresDeCaso(campos: Campo[], caso: CasoEjemplo): Valores {
  const { fico_range_low: bajo, fico_range_high: alto, ...datos } = caso.datos
  const origen: DatosSolicitud = {
    ...datos,
    cliente_identificacion: caso.cliente.identificacion,
    cliente_nombre: caso.cliente.nombre,
    autorizacion_datos: marcar(caso.cliente.autorizacion_datos),
    loan_amnt: caso.monto,
    int_rate: caso.tasa,
    fico: typeof bajo === 'number' && typeof alto === 'number' ? (bajo + alto) / 2 : null,
  }
  return Object.fromEntries(
    campos.map(({ clave }) => {
      if (clave === SIN_CONSULTAS) return [clave, marcar(datos.mths_since_recent_inq === null)]
      const valor = origen[clave]
      return [clave, typeof valor === 'number' ? numero(valor) : (valor ?? '')]
    }),
  )
}

/** Nombre del campo del formulario al que corresponde un error de la API. */
export function claveDeError(campoApi: string): string {
  const nombre = campoApi.replace(/^datos\./, '')
  if (nombre.startsWith('fico_range')) return 'fico'
  const equivalencias: Record<string, string> = {
    monto: 'loan_amnt',
    tasa: 'int_rate',
    'cliente.identificacion': 'cliente_identificacion',
    'cliente.nombre': 'cliente_nombre',
    'cliente.autorizacion_datos': 'autorizacion_datos',
  }
  return equivalencias[nombre] ?? nombre
}
