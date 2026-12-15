import { QueryClientProvider } from '@tanstack/react-query'
import { act, renderHook } from '@testing-library/react'
import type { ReactNode } from 'react'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { preguntarAngel } from './angel'
import { ErrorApi } from './cliente'
import { useAbrirSolicitud, useEvaluar, useHistorial } from './consultas'
import { reintentarConsulta } from './reintentos'
import { crearClienteConsultas } from './sesion'
import type { PeticionEvaluar } from './tipos'

const ACCESO = { solicitud_id: 1, identificacion: 'PRUEBA01' }
const SIN_CONEXION = /No se pudo conectar con el servidor/

let peticiones: number
let respuestas: (number | 'corte')[] // la última se repite

beforeEach(() => {
  vi.useFakeTimers()
  peticiones = 0
  vi.stubGlobal('fetch', async () => {
    const respuesta = respuestas[Math.min(peticiones++, respuestas.length - 1)]
    if (respuesta === 'corte') throw new TypeError('Failed to fetch')
    return new Response(JSON.stringify(respuesta === 200 ? { id: 1 } : { detail: 'Error del servidor' }), { status: respuesta })
  })
})
afterEach(() => vi.useRealTimers())

/** Con la configuración real de la aplicación. */
function usar<T>(hook: () => T) {
  const consultas = crearClienteConsultas()
  return renderHook(hook, {
    wrapper: ({ children }: { children: ReactNode }) => <QueryClientProvider client={consultas}>{children}</QueryClientProvider>,
  }).result
}
const avanzar = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms))

const CONSULTAS = [
  ['abrir una solicitud en ÁNGEL', () => useAbrirSolicitud(ACCESO)],
  ['consultar el historial', () => useHistorial({}, 1)],
] as const

it.each(CONSULTAS)('%s: sin respuesta, reintenta a los 1 y 3 segundos', async (_, hook) => {
  respuestas = ['corte', 'corte', 200]
  const r = usar<{ status: string }>(hook)
  await avanzar(990)
  expect(peticiones).toBe(1)
  await avanzar(20)
  expect(peticiones).toBe(2)
  await avanzar(2900)
  expect(peticiones).toBe(2)
  expect(r.current.status).toBe('pending') // mientras reintenta no muestra el error
  await avanzar(200)
  expect(peticiones).toBe(3)
  await avanzar(50) // lee el cuerpo de la respuesta
  expect(r.current.status).toBe('success')
})

it.each(CONSULTAS)('%s: se rinde después de dos reintentos', async (_, hook) => {
  respuestas = ['corte']
  const r = usar<{ error: Error | null }>(hook)
  await avanzar(60_000)
  expect(peticiones).toBe(3)
  expect(r.current.error?.message).toMatch(SIN_CONEXION)
})

it.each([404, 429, 500])('abrir una solicitud no se repite si el servidor respondió %i', async (estado) => {
  respuestas = [estado]
  const r = usar(() => useAbrirSolicitud(ACCESO))
  await avanzar(60_000)
  expect(peticiones).toBe(1) // repetir una identificación equivocada gastaría otro intento del bloqueo
  expect(r.current.isError).toBe(true)
})

it('las demás consultas conservan su regla: un error del servidor se repite una vez', async () => {
  respuestas = [500]
  usar(() => useHistorial({}, 1))
  await avanzar(60_000)
  expect(peticiones).toBe(2)
})

it('con la sesión terminada (401) ninguna consulta se repite', () => {
  expect(reintentarConsulta(0, new ErrorApi('Inicia sesión para continuar.', 401))).toBe(false)
})

it('calcular la PD no se repite', async () => {
  respuestas = ['corte', 200]
  const r = usar(() => useEvaluar())
  act(() => r.current.mutate({} as PeticionEvaluar))
  await avanzar(60_000)
  expect(peticiones).toBe(1)
  expect(r.current.error?.message).toMatch(SIN_CONEXION)
})

it('preguntarle a ÁNGEL no se repite', async () => {
  respuestas = ['corte', 200]
  const pregunta = { mensaje: 'Hola', conversacion_id: null, solicitud: null }
  await expect(preguntarAngel(pregunta, () => {}, new AbortController().signal)).rejects.toThrow(SIN_CONEXION)
  await avanzar(60_000)
  expect(peticiones).toBe(1)
})
