import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import type { Sesion } from '@/api/tipos'
import detalle from '@/pruebas/datos/detalle.json'
import explicacion from '@/pruebas/datos/explicacion.json'
import formulario from '@/pruebas/datos/formulario.json'
import historial from '@/pruebas/datos/historial.json'
import politica from '@/pruebas/datos/politica.json'
import { aProbabilidad, prepararFilas, sumaDeEfectos } from './explicacion'

const RUTA = `/analista/solicitudes/${detalle.id}`
const EXPLICACION = `GET /api${RUTA}/explicacion`

let rol: Sesion['rol']
let peticiones: string[]
let busquedas: unknown[]
let errorExplicacion: { estado: number; detail: string } | null

beforeEach(() => {
  rol = 'analista'
  peticiones = []
  busquedas = []
  errorExplicacion = null
  window.history.replaceState(null, '', RUTA)
  vi.resetModules() // cada prueba empieza con la memoria de consultas vacía
  vi.stubGlobal('fetch', async (ruta: string, opciones?: RequestInit) => {
    const metodo = opciones?.method ?? 'GET'
    peticiones.push(`${metodo} ${ruta}`)
    const responder = (cuerpo: unknown, status = 200) => new Response(JSON.stringify(cuerpo), { status })
    if (ruta === '/api/sesion') {
      if (metodo === 'DELETE') rol = null
      return metodo === 'DELETE' ? new Response(null, { status: 204 }) : responder({ rol, expira: null, demo: false })
    }
    if (ruta === '/api/politica') return responder(politica)
    if (ruta === '/api/formulario') return responder(formulario)
    if (ruta === '/api/solicitudes/buscar') {
      busquedas.push(JSON.parse(opciones!.body as string))
      return responder(historial)
    }
    if (ruta.endsWith('/explicacion')) {
      return errorExplicacion ? responder({ detail: errorExplicacion.detail }, errorExplicacion.estado) : responder(explicacion)
    }
    if (metodo === 'PATCH') {
      const requisito = detalle.requisitos.find((r) => ruta.endsWith(`/${r.id}`))
      return responder({ ...requisito, ...JSON.parse(opciones!.body as string) })
    }
    return responder(detalle)
  })
})

afterEach(() => window.history.replaceState(null, '', '/'))

async function abrir() {
  const { default: App } = await import('@/App')
  render(<App />)
  return userEvent.setup()
}

it('«Otros» completa la suma, que da la PD de la solicitud', () => {
  const { contribuciones, base, pd } = explicacion
  const total = sumaDeEfectos(contribuciones)
  for (const todas of [false, true]) {
    const filas = prepararFilas(contribuciones, formulario.opciones, todas)
    expect(filas).toHaveLength(todas ? 24 : 11)
    expect(filas.reduce((s, f) => s + f.efecto, 0)).toBeCloseTo(total, 10)
  }
  expect(aProbabilidad(base + total)).toBeCloseTo(pd, 5)
})

it('muestra la PD de partida, los 10 conceptos de mayor efecto y «Otros»', async () => {
  const usuario = await abrir()
  const tabla = await screen.findByRole('table')
  const filas = () => within(tabla).getAllByRole('row').slice(1)
  expect(filas()).toHaveLength(11)
  expect(screen.getByText('14,9 %')).toBeInTheDocument() // PD de partida
  expect(screen.getByText(/^La solicitud está en revisión manual/)).toBeInTheDocument()
  expect(screen.queryByText(/Tu solicitud/)).not.toBeInTheDocument()

  const celdas = (i: number) => within(filas()[i]).getAllByRole('cell').map((c) => c.textContent)
  expect(filas()[0]).toHaveTextContent('Subgrado LendingClub')
  expect(celdas(0)).toEqual(['D2', '', '+0,429', '×1,54'])
  expect(celdas(1)[0]).toBe('18,5 %')
  expect(celdas(4)[0]).toBe('Arriendo')
  expect(filas()[10]).toHaveTextContent('Otros14 conceptos')

  // Las barras salen del centro: a la derecha sube y a la izquierda baja
  const barra = (i: number) => within(filas()[i]).getByTestId('barra')
  expect(barra(0)).toHaveStyle({ left: '50%', width: '50%' })
  expect(barra(5)).toHaveStyle({ right: '50%' })

  await usuario.click(screen.getByRole('button', { name: 'Ver los 24 conceptos' }))
  expect(filas()).toHaveLength(24)
  expect(within(tabla).queryByText('Otros')).not.toBeInTheDocument()
  expect(barra(0)).toHaveStyle({ width: '50%' })
  await usuario.click(screen.getByRole('button', { name: 'Ver solo los 10 de mayor efecto' }))
  expect(filas()).toHaveLength(11)
})

it('cambia la revisión del analista', async () => {
  const usuario = await abrir()
  const lista = { name: 'Estado de Revisión del analista' }
  expect(await screen.findByRole('combobox', lista)).toHaveTextContent('En espera')
  await usuario.click(screen.getByRole('combobox', lista))
  await usuario.click(await screen.findByRole('option', { name: 'Completo' }))
  await waitFor(() => expect(screen.getByRole('combobox', lista)).toHaveTextContent('Completo'))
  expect(peticiones).toContain(`PATCH /api/solicitudes/${detalle.id}/requisitos/${detalle.requisitos[3].id}`)
  expect(screen.getByText('Revisión manual')).toBeInTheDocument() // la decisión no cambia
})

it('si se evaluó con otra versión del modelo, lo dice y deja cambiar los requisitos', async () => {
  errorExplicacion = { estado: 409, detail: 'La solicitud se evaluó con otra versión del modelo' }
  await abrir()
  expect(await screen.findByText(errorExplicacion.detail, {}, { timeout: 4000 })).toBeInTheDocument()
  expect(screen.queryByRole('table')).not.toBeInTheDocument()
  expect(screen.getByRole('combobox', { name: 'Estado de Revisión del analista' })).toBeInTheDocument()
})

it('al asesor no le muestra nada ni pide la explicación', async () => {
  rol = 'asesor'
  await abrir()
  expect(await screen.findByText('Esta vista es solo para el analista.')).toBeInTheDocument()
  expect(peticiones.filter((p) => p.includes('solicitudes'))).toEqual([])
})

it('una dirección inválida no consulta nada', async () => {
  window.history.replaceState(null, '', '/analista/solicitudes/1abc')
  await abrir()
  expect(await screen.findByText('La solicitud no existe')).toBeInTheDocument()
  expect(peticiones.filter((p) => p.includes('solicitudes'))).toEqual([])
})

it('sin sesión pide la clave', async () => {
  rol = null
  await abrir()
  expect(await screen.findByLabelText('Clave de acceso')).toBeInTheDocument()
  expect(peticiones).not.toContain(EXPLICACION)
})

const NOMBRE_FILA = `Ver solicitud ${detalle.id}: ${detalle.cliente_nombre}`

it('el asesor no ve el botón en el detalle', async () => {
  rol = 'asesor'
  window.history.replaceState(null, '', '/historial')
  const usuario = await abrir()
  await usuario.click(await screen.findByRole('button', { name: NOMBRE_FILA }))
  expect(await screen.findByText('Solo la cambia el analista.')).toBeInTheDocument()
  expect(screen.queryByRole('link', { name: 'Vista del analista' })).not.toBeInTheDocument()
})

it('se abre desde el detalle, vuelve con los filtros y al salir no queda nada', async () => {
  window.history.replaceState(null, '', '/historial')
  const usuario = await abrir()
  await usuario.type(await screen.findByLabelText('Buscar'), 'maría')
  await usuario.click(await screen.findByRole('button', { name: NOMBRE_FILA }))
  expect(await screen.findByText('Se cambia en la vista del analista.')).toBeInTheDocument()
  await usuario.click(screen.getByRole('link', { name: 'Vista del analista' }))
  await screen.findByRole('table', { name: /Efecto de cada concepto/ })
  expect(window.location.pathname).toBe(RUTA)

  await usuario.click(screen.getByRole('link', { name: 'Volver al historial' }))
  await screen.findByRole('dialog')
  await usuario.click(screen.getByRole('button', { name: 'Cerrar' }))
  expect(screen.getByLabelText('Buscar')).toHaveValue('maría')
  expect(busquedas.at(-1)).toMatchObject({ busqueda: 'maría' })

  // Por el menú se abre limpio
  await usuario.click(screen.getByRole('link', { name: 'Evaluar' }))
  await usuario.click(screen.getByRole('link', { name: 'Historial' }))
  expect(await screen.findByLabelText('Buscar')).toHaveValue('')

  // Y después de salir, «Atrás» no recupera nada
  await usuario.click(screen.getByRole('button', { name: 'Salir' }))
  await screen.findByLabelText('Clave de acceso')
  window.history.go(-2)
  await waitFor(() => expect(window.location.pathname).not.toBe('/'))
  expect(screen.getByLabelText('Clave de acceso')).toBeInTheDocument()
  expect(document.body).not.toHaveTextContent(detalle.cliente_nombre)
})
