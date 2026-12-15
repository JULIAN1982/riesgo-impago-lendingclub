import { ErrorApi } from './cliente'

/** Esperas antes de cada reintento, en milisegundos. */
const ESPERAS = [1000, 3000]

const sinRespuesta = (error: Error) => error instanceof ErrorApi && error.estado === undefined

/**
 * Un corte de red, como pasar de wifi a datos, deja la petición sin respuesta: se repite hasta dos veces.
 * Solo para consultas. Calcular la PD y preguntarle a ÁNGEL no se repiten, porque podrían quedar dos veces.
 */
export const reintentarSinRespuesta = (fallos: number, error: Error) => sinRespuesta(error) && fallos < ESPERAS.length

/** Además, si el servidor respondió con un error, se intenta una vez más. Con 401 no: la sesión terminó. */
export const reintentarConsulta = (fallos: number, error: Error) =>
  reintentarSinRespuesta(fallos, error) ||
  (!sinRespuesta(error) && fallos < 1 && !(error instanceof ErrorApi && error.estado === 401))

export const esperaReintento = (fallos: number) => ESPERAS[Math.min(fallos, ESPERAS.length - 1)]
