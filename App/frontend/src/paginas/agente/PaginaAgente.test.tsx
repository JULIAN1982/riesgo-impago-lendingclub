import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { act, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes, useLocation } from 'react-router'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import type { SolicitudResumen } from '@/api/tipos'
import { EnlaceAngel } from '@/components/comunes/EnlaceAngel'
import detalle from '@/pruebas/datos/detalle.json'
import politica from '@/pruebas/datos/politica.json'
import { PaginaAgente } from './PaginaAgente'
import type { Reconocimiento } from './useDictado'

const ACCESO = { solicitud_id: detalle.id, identificacion: detalle.cliente_identificacion }
const evento = (nombre: string, datos: object) => `event: ${nombre}\ndata: ${JSON.stringify(datos)}\n\n`
const FIN = evento('fin', { conversacion_id: 'charla-1' })

let disponible: boolean
let solicitud: object
let guardada: object
let partes: string[]
let retener: Promise<void> | null
let fallo: { estado: number; detalle: string } | null
let preguntas: { mensaje: string; conversacion_id: string | null; solicitud: object | null }[]

beforeEach(() => {
  disponible = true
  solicitud = detalle
  guardada = { conversacion_id: null, mensajes: [] }
  partes = [evento('texto', { texto: 'Tu solicitud está ' }), evento('texto', { texto: 'en revisión.' }), FIN]
  retener = null
  fallo = null
  preguntas = []
  vi.stubGlobal('fetch', async (ruta: string, opciones?: RequestInit) => {
    const responder = (cuerpo: unknown, status = 200) => new Response(JSON.stringify(cuerpo), { status })
    if (ruta === '/api/politica') return responder(politica)
    if (ruta === '/api/sesion') return responder({ rol: null, expira: null, demo: false })
    if (ruta === '/api/agente' && !opciones?.method) return responder({ disponible, max_caracteres: 500 })
    const cuerpo = JSON.parse(opciones!.body as string)
    if (ruta === '/api/agente/solicitud') {
      const coincide = cuerpo.solicitud_id === ACCESO.solicitud_id && cuerpo.identificacion === ACCESO.identificacion
      return coincide ? responder({ solicitud, ...guardada }) : responder({ detail: 'No encontramos la solicitud.' }, 404)
    }
    preguntas.push(cuerpo)
    if (fallo) return responder({ detail: fallo.detalle }, fallo.estado)
    return new Response(
      new ReadableStream({
        async start(flujo) {
          const [primera, ...resto] = partes
          flujo.enqueue(new TextEncoder().encode(primera))
          await retener
          for (const parte of resto) flujo.enqueue(new TextEncoder().encode(parte))
          flujo.close()
        },
      }),
    )
  })
})

async function abrir(acceso: object | null = ACCESO) {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <MemoryRouter initialEntries={[{ pathname: '/agente', state: acceso }]}>
        <PaginaAgente />
      </MemoryRouter>
    </QueryClientProvider>,
  )
  if (acceso) await screen.findByText(detalle.cliente_nombre)
  await waitFor(() => expect(screen.getByText('Bandas de riesgo')).toBeInTheDocument())
  return userEvent.setup()
}

const boton = (nombre: string) => screen.getByRole('button', { name: nombre })
const campo = () => screen.getByLabelText('Mensaje para ÁNGEL')
const mensajes = () => within(screen.getByRole('log'))

describe('con una solicitud', () => {
  it('muestra el cliente completo, el aviso y los datos reales del emblema', async () => {
    await abrir()
    expect(screen.getByText(`Identificación: ${detalle.cliente_identificacion} · Solicitud n.º ${detalle.id}`)).toBeInTheDocument()
    expect(campo()).toHaveAccessibleDescription(/No escribas datos personales/)
    const cantidad = (nombre: string) => screen.getByText(nombre, { selector: 'dt' }).nextElementSibling?.textContent
    const pendientes = detalle.requisitos.filter((r) => r.estado !== 'completo').length
    expect(cantidad('Cuotas del plan')).toBe('36')
    expect(cantidad('Bandas de riesgo')).toBe('5')
    expect(cantidad('Requisitos')).toBe(String(detalle.requisitos.length))
    expect(cantidad('Requisitos pendientes')).toBe(String(pendientes))
  })

  it('muestra la respuesta mientras llega y continúa la misma conversación', async () => {
    let soltar = () => {}
    retener = new Promise((listo) => (soltar = listo))
    const usuario = await abrir()
    await usuario.click(boton('¿Cuál es el estado de mi solicitud?'))
    expect(await mensajes().findByText('Tu solicitud está')).toBeInTheDocument()
    expect(screen.getByText('Respondiendo…')).toBeInTheDocument()
    expect(boton('¿Qué me falta?')).toBeDisabled()
    soltar()
    expect(await mensajes().findByText('Tu solicitud está en revisión.')).toBeInTheDocument()

    await usuario.type(campo(), '¿Y ahora?{Enter}')
    await waitFor(() => expect(preguntas).toHaveLength(2))
    expect(preguntas).toEqual([
      { mensaje: '¿Cuál es el estado de mi solicitud?', conversacion_id: null, solicitud: ACCESO },
      { mensaje: '¿Y ahora?', conversacion_id: 'charla-1', solicitud: null },
    ])
    await waitFor(() => expect(campo()).toHaveValue(''))
  })

  it('une los eventos que llegan partidos', async () => {
    const todo = partes.join('')
    partes = [todo.slice(0, 20), todo.slice(20, 75), todo.slice(75)]
    const usuario = await abrir()
    await usuario.click(boton('¿Qué me falta?'))
    expect(await mensajes().findByText('Tu solicitud está en revisión.')).toBeInTheDocument()
  })

  it('recupera la última conversación y permite empezar otra', async () => {
    guardada = {
      conversacion_id: 'charla-vieja',
      mensajes: [{ rol: 'usuario', contenido: 'Pregunta de ayer' }, { rol: 'angel', contenido: 'Respuesta de ayer' }],
    }
    const usuario = await abrir()
    expect(mensajes().getByText('Respuesta de ayer')).toBeInTheDocument()
    await usuario.click(boton('Nueva conversación'))
    expect(mensajes().queryByText('Respuesta de ayer')).not.toBeInTheDocument()
    await usuario.click(boton('¿Qué me falta?'))
    await waitFor(() => expect(preguntas).toHaveLength(1))
    expect(preguntas[0]).toMatchObject({ conversacion_id: null, solicitud: ACCESO })
  })
})

const sugeridas = () =>
  screen.getAllByRole('button').map((b) => b.textContent).filter((t) => t?.startsWith('¿') || t?.startsWith('Simular'))

describe('preguntas sugeridas', () => {
  const VIGENTE = [
    '¿Cuál es el estado de mi solicitud?', '¿Qué me falta?', '¿Cuánto pago cada mes?', 'Simular un abono extra', '¿Cómo funciona la revisión?',
  ]
  const RECHAZADA = [
    '¿Cuál es el estado de mi solicitud?', '¿Cuándo puedo volver a solicitar?', '¿Cuánto pagaría cada mes?', '¿Cómo funciona la revisión?',
  ]
  it.each([['Aprobar', VIGENTE], ['Revisar', VIGENTE], ['Rechazar', RECHAZADA]])('en %s', async (decision, esperadas) => {
    solicitud = { ...detalle, decision }
    await abrir()
    expect(sugeridas()).toEqual(esperadas)
  })

  it('sin solicitud', async () => {
    await abrir(null)
    expect(sugeridas()).toEqual(['Simular un abono extra', '¿Cómo funciona la revisión?'])
  })
})

describe('dictado', () => {
  let voz: Reconocimiento

  beforeEach(() => {
    vi.stubGlobal('SpeechRecognition', class {
      constructor() {
        voz = this as unknown as Reconocimiento
      }
      start() {}
      stop() {
        voz.onend?.()
      }
      abort() {}
    })
  })
  const decir = (...partes: string[]) => act(() => voz.onresult?.({ results: partes.map((transcript) => [{ transcript }]) }))
  const microfono = () => boton('Dictar por voz')

  it('escribe en el campo lo que se dice, en español de Colombia, sin enviarlo', async () => {
    const usuario = await abrir()
    await usuario.type(campo(), 'Hola,')
    await usuario.click(microfono())
    expect(voz).toMatchObject({ lang: 'es-CO', interimResults: true })
    expect(microfono()).toHaveAttribute('aria-pressed', 'true')
    decir('cuánto')
    decir('cuánto pago', ' cada mes')
    expect(campo()).toHaveValue('Hola, cuánto pago cada mes')
    await usuario.click(microfono())
    expect(microfono()).toHaveAttribute('aria-pressed', 'false')
    expect(preguntas).toEqual([])
  })

  it('al enviar deja de escuchar y no vuelve a llenar el campo', async () => {
    const usuario = await abrir()
    await usuario.click(microfono())
    decir('qué me falta')
    const tardio = voz
    await usuario.click(boton('Enviar mensaje'))
    await waitFor(() => expect(preguntas).toHaveLength(1))
    expect(preguntas[0].mensaje).toBe('qué me falta')
    expect(tardio.onresult).toBeNull()
    expect(campo()).toHaveValue('')
    expect(microfono()).toHaveAttribute('aria-pressed', 'false')
  })

  it('respeta el máximo de caracteres', async () => {
    const usuario = await abrir()
    await usuario.click(microfono())
    decir('a'.repeat(600))
    expect(campo()).toHaveValue('a'.repeat(500))
  })

  it('explica los errores del micrófono', async () => {
    const usuario = await abrir()
    await usuario.click(microfono())
    act(() => {
      voz.onerror?.({ error: 'not-allowed' })
      voz.onend?.()
    })
    expect(screen.getByRole('alert')).toHaveTextContent('no tiene permiso para usar el micrófono')
    expect(microfono()).toHaveAttribute('aria-pressed', 'false')
  })

  it('avisa quién procesa la voz', async () => {
    await abrir()
    expect(campo()).toHaveAccessibleDescription(/la voz la procesa tu navegador/)
  })

  it('en un navegador sin dictado no muestra el micrófono', async () => {
    vi.stubGlobal('SpeechRecognition', undefined)
    await abrir()
    expect(screen.queryByRole('button', { name: 'Dictar por voz' })).not.toBeInTheDocument()
    expect(campo()).not.toHaveAccessibleDescription(/la voz/)
  })
})

describe('errores', () => {
  it.each([
    ['antes de responder', () => (fallo = { estado: 429, detalle: 'Límite del día' }), 'Límite del día'],
    ['a mitad de la respuesta', () => (partes = [partes[0], evento('error', { mensaje: 'Se perdió la conexión' })]), 'Se perdió la conexión'],
    ['si se corta sin avisar', () => (partes = [partes[0]]), 'La respuesta se interrumpió. Intenta de nuevo.'],
  ])('%s, avisa y devuelve la pregunta al campo', async (_, preparar, aviso) => {
    preparar()
    const usuario = await abrir()
    await usuario.type(campo(), 'Mi pregunta{Enter}')
    expect(await screen.findByRole('alert')).toHaveTextContent(aviso)
    expect(campo()).toHaveValue('Mi pregunta')
    expect(mensajes().queryByText('Mi pregunta')).not.toBeInTheDocument()
    expect(mensajes().queryByText('Tu solicitud está')).not.toBeInTheDocument()
  })

  it('sin servicio, lo dice y no deja escribir', async () => {
    disponible = false
    await abrir()
    expect(await screen.findByRole('alert')).toHaveTextContent('ÁNGEL no está disponible')
    expect(campo()).toBeDisabled()
    expect(boton('¿Qué me falta?')).toBeDisabled()
  })
})

describe('sin solicitud', () => {
  it('solo sugiere preguntas generales', async () => {
    const usuario = await abrir(null)
    expect(screen.queryByRole('button', { name: '¿Qué me falta?' })).not.toBeInTheDocument()
    expect(screen.queryByText('Requisitos')).not.toBeInTheDocument()
    await usuario.click(boton('¿Cómo funciona la revisión?'))
    await waitFor(() => expect(preguntas).toHaveLength(1))
    expect(preguntas[0]).toMatchObject({ conversacion_id: null, solicitud: null })
  })

  it('vincula con número e identificación', async () => {
    const usuario = await abrir(null)
    await usuario.click(boton('Consultar mi solicitud'))
    expect(boton('Vincular solicitud')).toBeDisabled()
    await usuario.type(screen.getByLabelText('Número de solicitud'), String(detalle.id))
    await usuario.type(screen.getByLabelText('Número de identificación'), 'OTRA1')
    await usuario.click(boton('Vincular solicitud'))
    expect(await screen.findByRole('alert')).toHaveTextContent('No encontramos la solicitud.')

    await usuario.clear(screen.getByLabelText('Número de identificación'))
    await usuario.type(screen.getByLabelText('Número de identificación'), detalle.cliente_identificacion)
    await usuario.click(boton('Vincular solicitud'))
    expect(await screen.findByText(detalle.cliente_nombre)).toBeInTheDocument()

    await usuario.click(boton('Cambiar'))
    expect(await screen.findByRole('button', { name: 'Consultar mi solicitud' })).toBeInTheDocument()
  })
})

it('el enlace lleva la solicitud sin poner la identificación en la dirección', async () => {
  const Destino = () => {
    const { pathname, search, state } = useLocation()
    return <output>{JSON.stringify({ pathname, search, state })}</output>
  }
  render(
    <MemoryRouter>
      <Routes>
        <Route path="/" element={<EnlaceAngel solicitud={detalle as unknown as SolicitudResumen}>Ir</EnlaceAngel>} />
        <Route path="/agente" element={<Destino />} />
      </Routes>
    </MemoryRouter>,
  )
  await userEvent.click(screen.getByRole('link', { name: 'Ir' }))
  expect(JSON.parse(screen.getByRole('status').textContent!)).toEqual({ pathname: '/agente', search: '', state: { ...ACCESO, identificacion: null } })
})
