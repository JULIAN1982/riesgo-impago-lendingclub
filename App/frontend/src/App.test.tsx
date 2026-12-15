import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import type { Sesion } from '@/api/tipos'
import detalle from '@/pruebas/datos/detalle.json'
import historial from '@/pruebas/datos/historial.json'
import politica from '@/pruebas/datos/politica.json'

const SIN_SESION: Sesion = { rol: null, expira: null, demo: false }

let sesion: Sesion
let peticiones: string[]

beforeEach(() => {
  sesion = SIN_SESION
  peticiones = []
  window.history.replaceState(null, '', '/historial')
  vi.resetModules() // cada prueba empieza con la memoria de consultas vacía
  vi.stubGlobal('fetch', async (ruta: string, opciones?: RequestInit) => {
    const metodo = opciones?.method ?? 'GET'
    peticiones.push(`${metodo} ${ruta}`)
    const responder = (cuerpo: unknown, status = 200) => new Response(JSON.stringify(cuerpo), { status })
    if (ruta === '/api/politica') return responder(politica)
    if (ruta === '/api/agente') return responder({ disponible: true, max_caracteres: 500 })
    if (ruta === '/api/sesion') {
      if (metodo === 'DELETE') {
        sesion = SIN_SESION
        return new Response(null, { status: 204 })
      }
      if (metodo === 'POST') {
        const { clave } = JSON.parse(opciones!.body as string)
        if (clave === 'bloqueada') return responder({ detail: 'Demasiados intentos fallidos.' }, 429)
        if (clave !== 'buena') return responder({ detail: 'La clave no es correcta.' }, 401)
        sesion = { rol: 'asesor', expira: '2026-12-15T23:00:00Z', demo: false }
      }
      return responder(sesion)
    }
    if (!sesion.rol) return responder({ detail: 'Inicia sesión para continuar.' }, 401)
    if (ruta === '/api/agente/solicitud') return responder({ solicitud: detalle, conversacion_id: null, mensajes: [] })
    return responder(historial)
  })
})

afterEach(() => window.history.replaceState(null, '', '/'))

async function abrir() {
  const { default: App } = await import('./App')
  render(<App />)
  return userEvent.setup()
}

const campoClave = () => screen.findByLabelText('Clave de acceso')

it('sin sesión pide la clave y no consulta las solicitudes', async () => {
  const usuario = await abrir()
  expect(await campoClave()).toHaveAttribute('type', 'password')
  expect(peticiones.filter((p) => p.includes('solicitudes'))).toEqual([])
  expect(screen.queryByRole('button', { name: 'Salir' })).not.toBeInTheDocument()

  await usuario.click(screen.getByRole('link', { name: 'Consulta tu solicitud con ÁNGEL' }))
  expect(await screen.findByRole('button', { name: 'Consultar mi solicitud' })).toBeInTheDocument()
})

it('muestra la clave equivocada y el bloqueo, y entra con la correcta', async () => {
  const usuario = await abrir()
  await usuario.type(await campoClave(), 'mala{Enter}')
  expect(await screen.findByText('La clave no es correcta.')).toBeInTheDocument()
  expect(await campoClave()).toHaveValue('')
  await usuario.type(await campoClave(), 'bloqueada{Enter}')
  expect(await screen.findByText('Demasiados intentos fallidos.')).toBeInTheDocument()

  await usuario.type(await campoClave(), 'buena{Enter}')
  expect(await screen.findByRole('table')).toBeInTheDocument()
  expect(within(screen.getByRole('banner')).getByText('Asesor')).toBeInTheDocument()
})

it('al salir quita los datos y vuelve a pedir la clave', async () => {
  sesion = { rol: 'analista', expira: null, demo: false }
  const usuario = await abrir()
  await screen.findByRole('table')
  expect(screen.getByText('Analista')).toBeInTheDocument()
  await usuario.click(screen.getByRole('button', { name: 'Salir' }))
  await campoClave()
  expect(peticiones).toContain('DELETE /api/sesion')
  await waitFor(() => expect(window.location.pathname).toBe('/'))
  expect(screen.queryByRole('table')).not.toBeInTheDocument()
  expect(screen.queryByText('Analista')).not.toBeInTheDocument()
})

it('si la sesión terminó en el servidor, la siguiente petición vuelve al ingreso', async () => {
  sesion = { rol: 'asesor', expira: null, demo: false }
  const usuario = await abrir()
  await screen.findByRole('table')
  sesion = SIN_SESION
  await usuario.type(screen.getByLabelText('Buscar'), 'ana')
  await campoClave()
  expect(screen.queryByRole('table')).not.toBeInTheDocument()
})

it('con «Atrás» después de salir, ÁNGEL no muestra la solicitud que abrió el asesor', async () => {
  const estado = { usr: { solicitud_id: detalle.id, identificacion: null }, key: 'x', idx: 0 }
  window.history.replaceState(estado, '', '/agente')
  sesion = { rol: 'asesor', expira: null, demo: false }
  const usuario = await abrir()
  await screen.findByText(detalle.cliente_nombre)
  await usuario.click(screen.getByRole('link', { name: 'Historial' }))
  await screen.findByRole('table')
  await usuario.click(screen.getByRole('button', { name: 'Salir' }))
  await campoClave()

  window.history.back()
  await screen.findByRole('button', { name: 'Consultar mi solicitud' })
  expect(screen.queryByText(detalle.cliente_nombre)).not.toBeInTheDocument()
  expect(peticiones.filter((p) => p === 'POST /api/agente/solicitud')).toHaveLength(1)
})
