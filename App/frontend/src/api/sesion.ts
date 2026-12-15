import { MutationCache, QueryCache, QueryClient, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ErrorApi, conCuerpo, pedir, solicitar } from './cliente'
import { esperaReintento, reintentarConsulta } from './reintentos'
import type { RolDemo, Sesion } from './tipos'

const CLAVE = ['sesion']

/**
 * Modo demostración: el rol Cliente no abre sesión en el servidor, porque solo usa lo que es público.
 * Se recuerda en la pestaña para que siga al recargar.
 */
export interface SesionVista extends Sesion {
  cliente: boolean
}

const CLIENTE = 'rol-cliente'
const recordarCliente = (si: boolean) => (si ? sessionStorage.setItem(CLIENTE, 'si') : sessionStorage.removeItem(CLIENTE))
const conCliente = (s: Sesion): SesionVista => ({ ...s, cliente: s.demo && !s.rol && sessionStorage.getItem(CLIENTE) === 'si' })

const SIN_DATOS_PERSONALES = ['sesion', 'politica', 'modelo', 'angel'] // «angel» no conserva las solicitudes que abre

/** Borra de la memoria del navegador todo lo que se vio con la sesión. */
function olvidarDatos(consultas: QueryClient) {
  consultas.removeQueries({ predicate: (c) => !SIN_DATOS_PERSONALES.includes(c.queryKey[0] as string) })
  consultas.getMutationCache().clear()
}

function cerrar(consultas: QueryClient) {
  recordarCliente(false)
  consultas.setQueryData<SesionVista>(CLAVE, (s) => ({ rol: null, expira: null, demo: s?.demo ?? false, cliente: false }))
  olvidarDatos(consultas)
}

/** Si el servidor responde 401 a cualquier petición, la sesión terminó y vuelve la pantalla de ingreso. */
export function crearClienteConsultas(): QueryClient {
  const onError = (error: Error) => {
    if (error instanceof ErrorApi && error.estado === 401) cerrar(consultas)
  }
  const consultas = new QueryClient({
    queryCache: new QueryCache({ onError }),
    mutationCache: new MutationCache({ onError }),
    defaultOptions: {
      queries: { retry: reintentarConsulta, retryDelay: esperaReintento },
    },
  })
  return consultas
}

/** El servidor decide si la sesión sigue viva; se le pregunta cada minuto para cerrar la pantalla al vencer. */
export function useSesion() {
  const consultas = useQueryClient()
  return useQuery({
    queryKey: CLAVE,
    queryFn: async () => {
      const sesion = await pedir<Sesion>('/sesion')
      if (!sesion.rol) olvidarDatos(consultas)
      return conCliente(sesion)
    },
    staleTime: 10_000,
    refetchInterval: ({ state }) => (state.data?.rol ? 60_000 : false),
  })
}

export function useEntrar() {
  const consultas = useQueryClient()
  return useMutation({
    mutationFn: (clave: string) => pedir<Sesion>('/sesion', conCuerpo('POST', { clave })),
    onSuccess: (sesion) => consultas.setQueryData(CLAVE, conCliente(sesion)),
    gcTime: 0, // la clave no queda en memoria
  })
}

/** Solo en modo demostración. */
export function useElegirRol() {
  const consultas = useQueryClient()
  return useMutation({
    mutationFn: (rol: RolDemo) =>
      rol === 'cliente' ? pedir<Sesion>('/sesion') : pedir<Sesion>('/sesion', conCuerpo('POST', { rol })),
    onSuccess: (sesion, rol) => {
      recordarCliente(rol === 'cliente')
      consultas.setQueryData(CLAVE, conCliente(sesion))
    },
  })
}

export function useSalir() {
  const consultas = useQueryClient()
  return useMutation({
    mutationFn: () => solicitar('/sesion', { method: 'DELETE' }),
    onSuccess: () => cerrar(consultas),
  })
}
