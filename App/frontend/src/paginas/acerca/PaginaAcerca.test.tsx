import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import modelo from '@/pruebas/datos/modelo.json'
import politica from '@/pruebas/datos/politica.json'

let peticiones: string[]
let falla: boolean
let demo: boolean

beforeEach(() => {
  peticiones = []
  falla = false
  demo = false
  window.history.replaceState(null, '', '/acerca')
  vi.resetModules()
  vi.stubGlobal('fetch', async (ruta: string) => {
    peticiones.push(ruta)
    const responder = (cuerpo: unknown, status = 200) => new Response(JSON.stringify(cuerpo), { status })
    if (ruta === '/api/sesion') return responder({ rol: null, expira: null, demo })
    if (ruta === '/api/politica') return responder(politica)
    if (falla) return responder({ detail: 'Error de prueba' }, 500)
    return responder(modelo)
  })
})

afterEach(() => window.history.replaceState(null, '', '/'))

async function abrir() {
  const { default: App } = await import('@/App')
  render(<App />)
  return userEvent.setup()
}

const seccion = (nombre: string) => screen.findByRole('region', { name: nombre })

it('se ve sin sesión y en el orden aprobado', async () => {
  await abrir()
  await seccion('Qué hace')
  expect(screen.getAllByRole('heading', { level: 2 }).map((t) => t.textContent)).toEqual([
    'Qué hace', 'Con qué datos se construyó', 'Qué tan bien funciona', 'Cómo se decide', 'Límites', 'Privacidad',
  ])
  expect([...new Set(peticiones)].sort()).toEqual(['/api/modelo', '/api/politica', '/api/sesion'])
})

it('dice dónde se midió cada modelo y compara la PD con el impago por banda', async () => {
  await abrir()
  const desempeno = within(await seccion('Qué tan bien funciona'))
  for (const texto of ['14,35 %', '14,71 %', '0,7042', '0,6849', '· medido en la prueba', '· medido en la validación']) {
    expect(desempeno.getByText(texto)).toBeInTheDocument()
  }
  const bandas = within(desempeno.getByRole('figure')).getAllByRole('listitem')
  expect(bandas).toHaveLength(5)
  expect(bandas[0]).toHaveTextContent('PD media del modelo:4,5 %Impago real:4,2 %')
  expect(bandas[4]).toHaveTextContent('PD media del modelo:29,2 %Impago real:30,5 %')
})

it('muestra las decisiones y de qué depende la mejora', async () => {
  await abrir()
  const decision = await seccion('Cómo se decide')
  for (const texto of ['72,5 %', '16,3 %', '11,1 %']) expect(within(decision).getByText(texto)).toBeInTheDocument()
  expect(decision).toHaveTextContent('mejora la ganancia entre 15,8 % y 17,2 %')
  expect(decision).toHaveTextContent('15,8 % si se rechazan todas y 17,2 % si se aprueban todas')
})

it('declara los límites', async () => {
  await abrir()
  const limites = await seccion('Límites')
  expect(within(limites).getAllByRole('listitem')).toHaveLength(7)
  expect(limites).toHaveTextContent('30,5 % frente a 29,2 %')
  expect(limites).toHaveTextContent('En modo demostración, la aplicación funciona sin claves.')
})

it.each([
  [false, 'solo las ven el asesor y el analista', 'cualquier persona'],
  [true, 'cualquier persona puede entrar como asesor o analista', 'solo las ven'],
])('dice quién ve las solicitudes con demostración = %s', async (modo, dice, noDice) => {
  demo = modo
  await abrir()
  const privacidad = await seccion('Privacidad')
  await waitFor(() => expect(privacidad).toHaveTextContent(dice))
  expect(privacidad).not.toHaveTextContent(noDice)
  expect(privacidad).toHaveTextContent('Lo que escribas en el chat sí se procesa en un servicio externo')
})

it('el detalle técnico empieza cerrado y trae medidas, intervalos y versiones', async () => {
  const usuario = await abrir()
  const boton = await screen.findByRole('button', { name: 'Detalle técnico' })
  expect(screen.queryByRole('table')).not.toBeInTheDocument()
  await usuario.click(boton)
  const filas = within(screen.getByRole('table')).getAllByRole('row').slice(1)
  expect(filas.map((f) => within(f).getByRole('rowheader').textContent)).toEqual(['AUC', 'Gini', 'KS', 'Brier', 'ECE'])
  expect(filas[0]).toHaveTextContent('0,7042IC 95 %: 0,7007 a 0,70780,6849')
  expect(screen.getByText(/xgboost 2\.1\.1/)).toBeInTheDocument()
  expect(screen.getByText('xgboost+platt · 2026-12-15')).toBeInTheDocument()
})

it('si el servidor falla, permite reintentar', async () => {
  falla = true
  const usuario = await abrir()
  const reintentar = await screen.findByRole('button', { name: 'Reintentar' }, { timeout: 4000 })
  falla = false
  await usuario.click(reintentar)
  expect(await seccion('Qué hace')).toBeInTheDocument()
})
