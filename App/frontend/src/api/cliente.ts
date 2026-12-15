export interface ErrorCampo {
  campo: string
  mensaje: string
}

export class ErrorApi extends Error {
  campos: ErrorCampo[]
  estado?: number // código HTTP; no existe si no hubo respuesta

  constructor(mensaje: string, estado?: number, campos: ErrorCampo[] = []) {
    super(mensaje)
    this.name = 'ErrorApi'
    this.campos = campos
    this.estado = estado
  }
}

export const conCuerpo = (method: 'POST' | 'PATCH', cuerpo: unknown): RequestInit => ({
  method,
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(cuerpo),
})

/** Petición a /api. Los errores siempre llegan como ErrorApi, con un mensaje en español. */
export async function solicitar(ruta: string, opciones?: RequestInit): Promise<Response> {
  let respuesta: Response
  try {
    respuesta = await fetch(`/api${ruta}`, opciones)
  } catch {
    throw new ErrorApi('No se pudo conectar con el servidor. Revisa la conexión e intenta de nuevo.')
  }
  if (respuesta.ok) return respuesta

  const cuerpo = await respuesta.json().catch(() => null)
  if (Array.isArray(cuerpo?.detail)) throw new ErrorApi('Hay datos que el servidor no aceptó.', respuesta.status, cuerpo.detail)
  if (typeof cuerpo?.detail === 'string') throw new ErrorApi(cuerpo.detail, respuesta.status)
  throw new ErrorApi('El servidor no pudo responder. Intenta de nuevo en un momento.', respuesta.status)
}

export async function pedir<T>(ruta: string, opciones?: RequestInit): Promise<T> {
  return (await solicitar(ruta, opciones)).json()
}

export async function pedirArchivo(ruta: string, opciones?: RequestInit): Promise<Blob> {
  return (await solicitar(ruta, opciones)).blob()
}
