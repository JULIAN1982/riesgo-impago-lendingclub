import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { PeticionEvaluar } from '@/api/tipos'
import casos from '@/pruebas/datos/casos.json'
import formulario from '@/pruebas/datos/formulario.json'
import plan from '@/pruebas/datos/plan.json'
import politica from '@/pruebas/datos/politica.json'
import revisar from '@/pruebas/datos/revisar.json'
import { PaginaEvaluar } from './PaginaEvaluar'

let peticiones: PeticionEvaluar[]
let descargas: string[]
let estadoDocumento: number
let respuestaEvaluar: { estado: number; cuerpo: unknown }

beforeEach(() => {
  peticiones = []
  descargas = []
  estadoDocumento = 200
  respuestaEvaluar = { estado: 200, cuerpo: revisar }
  vi.stubGlobal('fetch', async (ruta: string, opciones?: RequestInit) => {
    const responder = (cuerpo: unknown, status = 200) => new Response(JSON.stringify(cuerpo), { status })
    const url = new URL(ruta, 'http://prueba')
    if (url.pathname === '/api/formulario') return responder(formulario)
    if (url.pathname === '/api/politica') return responder(politica)
    if (url.pathname === '/api/casos-ejemplo') return responder(casos)
    if (url.pathname === '/api/plan-pagos') {
      return responder({ ...plan, monto: Number(url.searchParams.get('monto')), tasa: Number(url.searchParams.get('tasa')) })
    }
    if (url.pathname.includes('/documento.')) {
      descargas.push(url.pathname)
      return estadoDocumento === 200 ? new Response('archivo') : responder({ detail: 'La solicitud no existe' }, estadoDocumento)
    }
    peticiones.push(JSON.parse(opciones!.body as string))
    return responder(respuestaEvaluar.cuerpo, respuestaEvaluar.estado)
  })
})

async function abrir() {
  const consultas = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={consultas}>
      <MemoryRouter>
        <PaginaEvaluar />
      </MemoryRouter>
    </QueryClientProvider>,
  )
  await screen.findByText('1. Datos del crédito')
  await waitFor(() => expect(boton('Cargar caso de ejemplo')).toBeEnabled())
  return userEvent.setup()
}

const boton = (nombre: string) => screen.getByRole('button', { name: nombre })
const campo = (nombre: RegExp) => screen.getByLabelText(nombre)

describe('formulario', () => {
  it('empieza con los esenciales vacíos y los avanzados con su valor típico', async () => {
    const usuario = await abrir()
    expect(campo(/^Monto solicitado/)).toHaveValue('')
    expect(campo(/^Ingreso anual/)).toHaveValue('')
    expect(screen.getByText('Loan amount (USD)')).toBeInTheDocument()
    expect(screen.getByText('Usa solo datos ficticios.')).toBeInTheDocument()

    await usuario.click(screen.getByText(/Datos de buró avanzados · 12 campos/))
    expect(campo(/^Uso de tarjetas bancarias/)).toHaveValue('69')
    expect(campo(/^Meses desde el crédito de cuotas/)).toHaveValue('128')
  })

  it('no evalúa si faltan campos esenciales', async () => {
    const usuario = await abrir()
    await usuario.click(boton('Calcular PD'))
    expect(await screen.findAllByText('Completa este campo')).toHaveLength(12)
    expect(screen.getByText('Sin la autorización del cliente no se puede calcular')).toBeInTheDocument()
    expect(screen.getAllByText('Selecciona una opción')).toHaveLength(3)
    expect(peticiones).toHaveLength(0)
  })

  it('en solicitud nueva cambia el nombre de la tasa y no pide subgrado', async () => {
    const usuario = await abrir()
    expect(campo(/^Tasa de interés anual/)).toBeInTheDocument()
    await usuario.click(screen.getByRole('tab', { name: 'Solicitud nueva' }))
    expect(campo(/^Tasa ofrecida por la entidad \(%\)/)).toBeInTheDocument()
    await usuario.type(campo(/^Tasa ofrecida/), '5')
    expect(screen.getByText(/Fuera del rango habitual/)).toBeInTheDocument()
    expect(screen.getByText(/La fija la entidad/)).toBeInTheDocument()
    expect(screen.queryByText('Subgrado LendingClub')).not.toBeInTheDocument()
  })

  it('muestra la cuota estimada que calcula el backend', async () => {
    const usuario = await abrir()
    await usuario.type(campo(/^Monto solicitado/), '12000')
    await usuario.type(campo(/^Tasa de interés/), '11,5')
    await usuario.type(campo(/^Ingreso anual/), '34600')
    expect(await screen.findByText('$395,71')).toBeInTheDocument()
    expect(screen.getByText('13,7 %')).toBeInTheDocument()
    expect(campo(/^Monto solicitado/)).toHaveValue('12.000')
  })

  it('avisa si un valor está fuera de rango, sin bloquearlo', async () => {
    const usuario = await abrir()
    await usuario.type(campo(/^Monto solicitado/), '50000')
    expect(screen.getByText(/Fuera del rango habitual \(1\.000 – 35\.000\)/)).toBeInTheDocument()
    await usuario.clear(campo(/^Monto solicitado/))
    await usuario.type(campo(/^Monto solicitado/), 'doce')
    await usuario.click(boton('Calcular PD'))
    expect(await screen.findByText(/Escribe un número/)).toBeInTheDocument()
  })
})

describe('datos del cliente', () => {
  const ERROR_ID = 'Solo letras y números, sin espacios, de 5 a 20 caracteres'

  it('valida la identificación y el nombre', async () => {
    const usuario = await abrir()
    await usuario.type(campo(/^Número de identificación/), '12 345')
    await usuario.type(campo(/^Nombre completo/), 'Al')
    await usuario.click(boton('Calcular PD'))
    expect(await screen.findByText(ERROR_ID)).toBeInTheDocument()
    expect(screen.getByText('Debe tener entre 3 y 100 caracteres')).toBeInTheDocument()
  })

  it('no cambia el número de identificación al salir del campo', async () => {
    const usuario = await abrir()
    await usuario.type(campo(/^Número de identificación/), '1020304050')
    await usuario.tab()
    expect(campo(/^Número de identificación/)).toHaveValue('1020304050')
  })

  it('sin la autorización no calcula', async () => {
    const usuario = await abrir()
    await usuario.click(boton('Cargar caso de ejemplo'))
    expect(campo(/^Nombre completo/)).toHaveValue('Cliente de prueba 01')
    expect(campo(/^Número de identificación/)).toHaveValue('PRUEBA01')
    await usuario.click(screen.getByRole('checkbox', { name: /Ley 1581 de 2012/ }))
    await usuario.click(boton('Calcular PD'))
    expect(await screen.findByText(/Sin la autorización del cliente/)).toBeInTheDocument()
    expect(peticiones).toHaveLength(0)
  })
})

describe('evaluación', () => {
  it('un caso de ejemplo se envía igual a como lo entregó la API', async () => {
    const usuario = await abrir()
    for (const caso of casos) {
      await usuario.click(boton('Cargar caso de ejemplo'))
      await usuario.click(boton('Calcular PD'))
      await screen.findByText('probabilidad de impago')
      expect(peticiones.at(-1)).toEqual({ cliente: caso.cliente, modo: 'cliente_lc', monto: caso.monto, tasa: caso.tasa, datos: caso.datos })
    }
  })

  it('en solicitud nueva no envía el subgrado', async () => {
    const usuario = await abrir()
    await usuario.click(screen.getByRole('tab', { name: 'Solicitud nueva' }))
    await usuario.click(boton('Cargar caso de ejemplo'))
    await usuario.click(boton('Calcular PD'))
    await waitFor(() => expect(peticiones).toHaveLength(1))
    expect(peticiones[0].modo).toBe('solicitud_nueva')
    expect(peticiones[0].datos).not.toHaveProperty('sub_grade')
  })

  it('muestra resultado, requisitos de la sección 7 y plan de pagos', async () => {
    const usuario = await abrir()
    await usuario.click(boton('Cargar caso de ejemplo'))
    await usuario.click(boton('Calcular PD'))

    const panel = screen.getByRole('complementary')
    expect(await within(panel).findByText('31,6 %')).toBeInTheDocument()
    expect(within(panel).getByText('PD mayor que 22,9 %')).toBeInTheDocument()
    expect(within(panel).getByText('Promedio 14,4 %')).toBeInTheDocument()
    // 14,35 % sobre una escala de 0 % a 60 %
    expect(parseFloat(within(panel).getByTestId('marca-promedio').style.left)).toBeCloseTo(23.92, 1)
    expect(within(panel).getByText('+0,7 %')).toBeInTheDocument()
    expect(within(panel).getByText('Revisión manual')).toBeInTheDocument()
    expect(within(panel).getByText(/entre −1 % y \+1 %/)).toBeInTheDocument()

    const requisitos = within(panel).getAllByRole('listitem').map((li) => li.textContent)
    expect(requisitos).toEqual([
      'Verificación de identidadPendiente',
      'Soporte de ingresoscertificado laboral o declaración de rentaPendiente',
      'Extractos bancarios de los últimos 3 mesesPendiente',
      'Revisión del analistaEn espera',
    ])
    expect(await screen.findAllByRole('row')).toHaveLength(37)
    expect(screen.getByText('$14.245,63')).toBeInTheDocument()
  })

  it('avisa si los datos cambian después del resultado y lo borra al cambiar de modo', async () => {
    const usuario = await abrir()
    await usuario.click(boton('Cargar caso de ejemplo'))
    await usuario.click(boton('Calcular PD'))
    await screen.findByText('31,6 %')
    expect(screen.queryByText(/Cambiaste datos/)).not.toBeInTheDocument()

    await usuario.type(campo(/^Ingreso anual/), '0')
    expect(screen.getByText(/Cambiaste datos/)).toBeInTheDocument()
    await usuario.click(screen.getByRole('tab', { name: 'Solicitud nueva' }))
    expect(screen.queryByText('31,6 %')).not.toBeInTheDocument()
  })

  it('descarga el PDF y el Excel de la solicitud calculada', async () => {
    vi.stubGlobal('URL', Object.assign(URL, { createObjectURL: () => 'blob:prueba', revokeObjectURL: () => {} }))
    const clic = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {})
    const usuario = await abrir()
    expect(screen.queryByRole('button', { name: 'Descargar PDF' })).not.toBeInTheDocument()
    await usuario.click(boton('Cargar caso de ejemplo'))
    await usuario.click(boton('Calcular PD'))

    await usuario.click(await screen.findByRole('button', { name: 'Descargar PDF' }))
    await waitFor(() => expect(boton('Descargar Excel')).toBeEnabled())
    await usuario.click(boton('Descargar Excel'))
    await waitFor(() => expect(clic).toHaveBeenCalledTimes(2))
    expect(descargas).toEqual(['pdf', 'xlsx'].map((e) => `/api/solicitudes/${revisar.id}/documento.${e}`))
    expect(screen.queryByText(/CSV/)).not.toBeInTheDocument()

    estadoDocumento = 404
    await usuario.click(boton('Descargar PDF'))
    expect(await screen.findByText('La solicitud no existe')).toBeInTheDocument()
    clic.mockRestore()
  })

  it('pone los errores del servidor en su campo', async () => {
    respuestaEvaluar = { estado: 422, cuerpo: { detail: [{ campo: 'datos.bc_util', mensaje: 'Error de prueba' }] } }
    const usuario = await abrir()
    await usuario.click(boton('Cargar caso de ejemplo'))
    await usuario.click(boton('Calcular PD'))
    expect(await screen.findByText('Error de prueba')).toBeInTheDocument() // abre la sección avanzada
    expect(screen.getByText('Hay datos que el servidor no aceptó.')).toBeInTheDocument()
  })
})
