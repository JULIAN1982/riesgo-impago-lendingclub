import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import type { Sesion } from '@/api/tipos'
import detalle from '@/pruebas/datos/detalle.json'
import formulario from '@/pruebas/datos/formulario.json'
import historial from '@/pruebas/datos/historial.json'
import modelo from '@/pruebas/datos/modelo.json'
import politica from '@/pruebas/datos/politica.json'

const FRANJA = 'Modo demostración: el acceso por roles no está protegido. Datos ficticios.'

let rol: Sesion['rol']
let aperturas: unknown[]

beforeEach(() => {
  rol = null
  aperturas = []
  sessionStorage.clear()
  window.history.replaceState(null, '', '/')
  vi.resetModules()
  vi.stubGlobal('fetch', async (ruta: string, opciones?: RequestInit) => {
    const responder = (cuerpo: unknown, status = 200) => new Response(JSON.stringify(cuerpo), { status })
    if (ruta === '/api/sesion') {
      if (opciones?.method === 'DELETE') {
        rol = null
        return new Response(null, { status: 204 })
      }
      if (opciones?.method === 'POST') rol = JSON.parse(opciones.body as string).rol
      return responder({ rol, expira: null, demo: true })
    }
    if (ruta === '/api/politica') return responder(politica)
    if (ruta === '/api/modelo') return responder(modelo)
    if (ruta === '/api/agente') return responder({ disponible: true, max_caracteres: 500 })
    if (ruta === '/api/agente/solicitud') {
      aperturas.push(JSON.parse(opciones!.body as string))
      return responder({ solicitud: detalle, conversacion_id: null, mensajes: [] })
    }
    if (!rol) return responder({ detail: 'Inicia sesión para continuar.' }, 401)
    if (ruta === '/api/formulario') return responder(formulario)
    if (ruta === '/api/casos-ejemplo') return responder([])
    return responder(historial)
  })
})

afterEach(() => window.history.replaceState(null, '', '/'))

async function abrir() {
  const { default: App } = await import('./App')
  const vista = render(<App />)
  return { usuario: userEvent.setup(), vista }
}

const selector = () => screen.findByRole('heading', { name: 'Entrar como:' })
const boton = (nombre: string) => screen.getByRole('button', { name: nombre })
const enEncabezado = (texto: string) => within(screen.getAllByRole('banner')[0]).getByText(texto)

it('ofrece los tres roles, sin pedir clave', async () => {
  await abrir()
  await selector()
  for (const nombre of ['Asesor', 'Analista', 'Cliente']) expect(boton(nombre)).toBeInTheDocument()
  expect(screen.queryByLabelText('Clave de acceso')).not.toBeInTheDocument()
  expect(screen.getByText(FRANJA)).toBeInTheDocument()
})

it.each(['/', '/historial', '/agente', '/acerca', '/no-existe'])('muestra la franja en %s', async (ruta) => {
  rol = 'asesor'
  window.history.replaceState(null, '', ruta)
  await abrir()
  expect(await screen.findByText(FRANJA)).toBeInTheDocument()
})

it('entra como analista y «Salir» permite cambiar de rol', async () => {
  window.history.replaceState(null, '', '/historial')
  const { usuario } = await abrir()
  await selector()
  await usuario.click(boton('Analista'))
  expect(await screen.findByRole('table')).toBeInTheDocument()
  expect(enEncabezado('Analista')).toBeInTheDocument()

  await usuario.click(boton('Salir'))
  await selector()
  expect(screen.getByText(FRANJA)).toBeInTheDocument()
  await usuario.click(boton('Asesor'))
  expect(await screen.findByRole('button', { name: 'Calcular PD' })).toBeInTheDocument()
  expect(enEncabezado('Asesor')).toBeInTheDocument()
})

it('el Cliente va a ÁNGEL, pone número e identificación, sigue al recargar y no entra al historial', async () => {
  const { usuario, vista } = await abrir()
  await selector()
  await usuario.click(boton('Cliente'))
  await usuario.click(await screen.findByRole('button', { name: 'Consultar mi solicitud' }))
  expect(aperturas).toEqual([])
  await usuario.type(screen.getByLabelText('Número de solicitud'), String(detalle.id))
  await usuario.type(screen.getByLabelText('Número de identificación'), detalle.cliente_identificacion)
  await usuario.click(boton('Vincular solicitud'))
  expect(await screen.findByText(detalle.cliente_nombre)).toBeInTheDocument()
  expect(aperturas).toEqual([{ solicitud_id: detalle.id, identificacion: detalle.cliente_identificacion }])

  vista.unmount()
  vi.resetModules()
  const { usuario: otra } = await abrir()
  expect(await screen.findByText(detalle.cliente_nombre)).toBeInTheDocument()
  expect(enEncabezado('Cliente')).toBeInTheDocument()

  await otra.click(screen.getByRole('link', { name: 'Historial' }))
  await selector()
  expect(screen.queryByRole('table')).not.toBeInTheDocument()
})

it('después de «Salir», «Atrás» no vuelve a mostrar la solicitud del Cliente', async () => {
  const acceso = { solicitud_id: detalle.id, identificacion: detalle.cliente_identificacion }
  sessionStorage.setItem('rol-cliente', 'si')
  window.history.replaceState({ usr: acceso, key: 'x', idx: 0 }, '', '/agente')
  const { usuario } = await abrir()
  await screen.findByText(detalle.cliente_nombre)
  await usuario.click(screen.getByRole('link', { name: 'Acerca del modelo' }))
  await usuario.click(boton('Salir'))
  await selector()

  window.history.back()
  await waitFor(() => expect(window.location.pathname).toBe('/agente'))
  await selector()
  await usuario.click(boton('Cliente'))
  await screen.findByRole('button', { name: 'Consultar mi solicitud' })
  expect(screen.queryByText(detalle.cliente_nombre)).not.toBeInTheDocument()
  expect(aperturas).toHaveLength(1)
})
