import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import detalle from '@/pruebas/datos/detalle.json'
import formulario from '@/pruebas/datos/formulario.json'
import historial from '@/pruebas/datos/historial.json'
import politica from '@/pruebas/datos/politica.json'
import { SIN_FILTROS, fechasInvertidas, paraApi } from './filtros'
import { PaginaHistorial } from './PaginaHistorial'

const VACIO = {
  total: 0, pagina: 1, tamano: 20, elementos: [],
  indicadores: { total: 0, pd_promedio: null, aprobadas: null, en_revision: null, rechazadas: null },
}

let consultas: object[]
let exportaciones: object[]
let cambios: { ruta: string; cuerpo: unknown }[]
let respuesta: { estado: number; cuerpo: unknown }
let estadoCambio: number

beforeEach(() => {
  consultas = []
  exportaciones = []
  cambios = []
  respuesta = { estado: 200, cuerpo: historial }
  estadoCambio = 200
  vi.stubGlobal('fetch', async (ruta: string, opciones?: RequestInit) => {
    const responder = (cuerpo: unknown, status = 200) => new Response(JSON.stringify(cuerpo), { status })
    const url = new URL(ruta, 'http://prueba')
    if (url.pathname === '/api/formulario') return responder(formulario)
    if (url.pathname === '/api/politica') return responder(politica)
    if (url.pathname === '/api/sesion') return responder({ rol: 'asesor', expira: null, demo: false })
    if (url.pathname === '/api/solicitudes/buscar') {
      const peticion = JSON.parse(opciones!.body as string)
      consultas.push(peticion)
      const cuerpo = respuesta.cuerpo as typeof historial
      return responder({ ...cuerpo, pagina: peticion.pagina }, respuesta.estado)
    }
    if (url.pathname === '/api/solicitudes/exportar.xlsx') {
      exportaciones.push(JSON.parse(opciones!.body as string))
      return new Response('archivo')
    }
    if (opciones?.method === 'PATCH') {
      const cuerpo = JSON.parse(opciones.body as string)
      cambios.push({ ruta: url.pathname, cuerpo })
      if (estadoCambio !== 200) return responder({ detail: 'Error de prueba' }, estadoCambio)
      const requisito = detalle.requisitos.find((r) => url.pathname.endsWith(`/${r.id}`))
      return responder({ ...requisito, ...cuerpo })
    }
    return responder(detalle)
  })
})

async function abrir() {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <MemoryRouter>
        <PaginaHistorial />
      </MemoryRouter>
    </QueryClientProvider>,
  )
  await waitFor(() => expect(screen.queryByText('Cargando solicitudes…')).not.toBeInTheDocument())
  return userEvent.setup()
}

const boton = (nombre: string) => screen.getByRole('button', { name: nombre })

async function elegir(usuario: ReturnType<typeof userEvent.setup>, lista: string, opcion: string) {
  await usuario.click(screen.getByRole('combobox', { name: lista }))
  await usuario.click(await screen.findByRole('option', { name: opcion }))
}

describe('filtros', () => {
  it('convierte los días de Colombia en los límites de la API', () => {
    const filtros = paraApi({ ...SIN_FILTROS, desde: '2026-12-01', hasta: '2026-12-31', busqueda: '  ana ' })
    expect(filtros).toEqual({
      desde: '2026-12-01T00:00:00-05:00', hasta: '2027-01-01T00:00:00-05:00', busqueda: 'ana',
    })
    expect(paraApi(SIN_FILTROS)).toEqual({})
    expect(paraApi({ ...SIN_FILTROS, desde: '0002-12-01' })).toEqual({}) // año a medio escribir
    expect(fechasInvertidas({ ...SIN_FILTROS, desde: '2026-12-02', hasta: '2026-12-01' })).toBe(true)
    expect(fechasInvertidas({ ...SIN_FILTROS, desde: '2026-12-01', hasta: '2026-12-01' })).toBe(false)
  })
})

describe('tabla e indicadores', () => {
  it('muestra las columnas aprobadas y "No registrado" en las antiguas', async () => {
    await abrir()
    expect(screen.getAllByRole('columnheader').map((c) => c.textContent)).toEqual([
      'Fecha', 'Cliente', 'Identificación', 'Modo', 'Propósito', 'Monto', 'PD', 'Banda', 'Decisión',
    ])
    const [, antigua, reciente] = screen.getAllByRole('row')
    expect(historial.elementos[0].cliente_nombre).toBeNull()
    expect(within(antigua).getAllByText('No registrado')).toHaveLength(2)
    expect(within(reciente).getByText(historial.elementos[1].cliente_nombre!)).toBeInTheDocument()
    expect(within(reciente).getByText(historial.elementos[1].cliente_identificacion!)).toBeInTheDocument()
  })

  it('muestra los indicadores que calcula el backend', async () => {
    await abrir()
    for (const texto of ['24', '14,1 %', '66,7 %', '25,0 % / 8,3 %']) expect(screen.getByText(texto)).toBeInTheDocument()
  })

  it('pagina de a 20 y vuelve a la primera al filtrar', async () => {
    const usuario = await abrir()
    expect(screen.getByText('Solicitudes 1 a 20 de 24')).toBeInTheDocument()
    expect(boton('Anterior')).toBeDisabled()
    await usuario.click(boton('Siguiente'))
    expect(await screen.findByText('Solicitudes 21 a 24 de 24')).toBeInTheDocument()
    expect(consultas.at(-1)).toEqual({ pagina: 2, tamano: 20 })
    expect(boton('Siguiente')).toBeDisabled()

    await elegir(usuario, 'Decisión', 'Rechazar')
    await waitFor(() => expect(consultas.at(-1)).toEqual({ decision: 'Rechazar', pagina: 1, tamano: 20 }))
  })

  it('combina búsqueda, fechas y listas, y los limpia', async () => {
    const usuario = await abrir()
    await usuario.type(screen.getByLabelText('Buscar'), 'ñáñez')
    fireEvent.change(screen.getByLabelText('Desde'), { target: { value: '2026-12-01' } })
    await elegir(usuario, 'Modo', 'Solicitud nueva')
    await elegir(usuario, 'Banda', 'D')
    await waitFor(() =>
      expect(consultas.at(-1)).toEqual({
        busqueda: 'ñáñez', desde: '2026-12-01T00:00:00-05:00', modo: 'solicitud_nueva', banda: 'D', pagina: 1, tamano: 20,
      }),
    )
    await usuario.click(boton('Limpiar filtros'))
    expect(screen.getByLabelText('Buscar')).toHaveValue('')
    expect(boton('Limpiar filtros')).toBeDisabled()
  })

  it('distingue entre no tener solicitudes y no encontrar', async () => {
    respuesta = { estado: 200, cuerpo: VACIO }
    const usuario = await abrir()
    expect(screen.getByText('Todavía no hay solicitudes evaluadas.')).toBeInTheDocument()
    expect(screen.getAllByText('—')).toHaveLength(3)
    await usuario.type(screen.getByLabelText('Buscar'), 'nadie')
    expect(await screen.findByText('Ninguna solicitud cumple los filtros.')).toBeInTheDocument()
  })

  it('muestra el error del servidor y permite reintentar', async () => {
    respuesta = { estado: 500, cuerpo: { detail: 'Sin conexión a la base' } }
    const usuario = await abrir()
    expect(screen.getByText('Sin conexión a la base')).toBeInTheDocument()
    respuesta = { estado: 200, cuerpo: historial }
    await usuario.click(boton('Reintentar'))
    expect(await screen.findByRole('table')).toBeInTheDocument()
  })
})

it('exporta con los filtros que se ven', async () => {
  vi.stubGlobal('URL', Object.assign(URL, { createObjectURL: () => 'blob:prueba', revokeObjectURL: () => {} }))
  const clic = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => {})
  const usuario = await abrir()
  await elegir(usuario, 'Decisión', 'Aprobar')
  await usuario.type(screen.getByLabelText('Buscar'), 'ana')
  await usuario.click(boton('Exportar Excel')) // sin esperar el retraso de la búsqueda
  await waitFor(() => expect(clic).toHaveBeenCalledOnce())
  expect(exportaciones).toEqual([{ busqueda: 'ana', decision: 'Aprobar' }])
  clic.mockRestore()
})

describe('detalle', () => {
  async function abrirDetalle() {
    const usuario = await abrir()
    const { id, cliente_nombre } = detalle
    await usuario.click(boton(`Ver solicitud ${id}: ${cliente_nombre}`))
    const panel = await screen.findByRole('dialog')
    await within(panel).findByText('Datos ingresados')
    return { usuario, panel }
  }

  it('muestra cliente, fecha de autorización, resultado y datos ingresados', async () => {
    const { usuario, panel } = await abrirDetalle()
    const dato = (nombre: RegExp) => within(panel).getByText(nombre, { selector: 'dt' }).nextElementSibling
    expect(dato(/^Nombre completo/)).toHaveTextContent(detalle.cliente_nombre)
    expect(dato(/^Número de identificación/)).toHaveTextContent(detalle.cliente_identificacion)
    expect(dato(/^Fecha de autorización/)).toHaveTextContent(/^15\/12\/2026 \d\d:\d\d$/)
    expect(dato(/^Puntaje FICO/)).toHaveTextContent(/^\d{3}$/)
    expect(dato(/^Propósito/)).toHaveTextContent(detalle.proposito)
    expect(within(panel).getByText('probabilidad de impago')).toBeInTheDocument()
    expect(within(panel).getByRole('button', { name: 'Descargar PDF' })).toBeInTheDocument()

    await usuario.click(within(panel).getByRole('button', { name: 'Cerrar' }))
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument())
    await waitFor(() => expect(boton(`Ver solicitud ${detalle.id}: ${detalle.cliente_nombre}`)).toHaveFocus())
  })

  it('cambia un requisito, pero no la revisión del analista', async () => {
    const { usuario, panel } = await abrirDetalle()
    expect(within(panel).getAllByRole('combobox')).toHaveLength(3)
    expect(within(panel).getByText('Solo la cambia el analista.')).toBeInTheDocument()

    await elegir(usuario, 'Estado de Verificación de identidad', 'Completo')
    await waitFor(() => expect(screen.getByRole('combobox', { name: /Verificación de identidad/ })).toHaveTextContent('Completo'))
    const ruta = `/api/solicitudes/${detalle.id}/requisitos/${detalle.requisitos[0].id}`
    expect(cambios).toEqual([{ ruta, cuerpo: { estado: 'completo' } }])

    estadoCambio = 500
    await elegir(usuario, 'Estado de Extractos bancarios de los últimos 3 meses', 'Completo')
    expect(await screen.findByText('Error de prueba')).toBeInTheDocument()
    expect(screen.getByRole('combobox', { name: /Extractos bancarios/ })).toHaveTextContent('Pendiente')
  })
})
