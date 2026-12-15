import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { guardarArchivo } from '@/lib/descarga'
import { conCuerpo, pedir, pedirArchivo } from './cliente'
import { esperaReintento, reintentarSinRespuesta } from './reintentos'
import type {
  AcercaModelo,
  AccesoSolicitud,
  AjustesAngel,
  CasoEjemplo,
  ConversacionAbierta,
  EstadoRequisito,
  ExplicacionShap,
  FiltrosHistorial,
  Formulario,
  PaginaSolicitudes,
  PeticionEvaluar,
  PlanPagos,
  Politica,
  Requisito,
  SolicitudDetalle,
  SolicitudEvaluada,
} from './tipos'

// Estos datos salen de archivos del servidor: no cambian mientras la app está abierta
const FIJO = { staleTime: Infinity }

export const useFormulario = () =>
  useQuery({ queryKey: ['formulario'], queryFn: () => pedir<Formulario>('/formulario'), ...FIJO })

export const usePolitica = () =>
  useQuery({ queryKey: ['politica'], queryFn: () => pedir<Politica>('/politica'), ...FIJO })

export const useAcercaModelo = () =>
  useQuery({ queryKey: ['modelo'], queryFn: () => pedir<AcercaModelo>('/modelo'), ...FIJO })

export const useCasosEjemplo = () =>
  useQuery({ queryKey: ['casos-ejemplo'], queryFn: () => pedir<CasoEjemplo[]>('/casos-ejemplo'), ...FIJO })

/** Sin monto o tasa no se consulta. */
export const usePlanPagos = (credito: { monto: number; tasa: number } | null) =>
  useQuery({
    queryKey: ['plan-pagos', credito?.monto, credito?.tasa],
    queryFn: () => pedir<PlanPagos>(`/plan-pagos?monto=${credito!.monto}&tasa=${credito!.tasa}`),
    enabled: credito !== null,
    ...FIJO,
  })

export const useEvaluar = () =>
  useMutation({
    mutationFn: (peticion: PeticionEvaluar) =>
      pedir<SolicitudEvaluada>('/evaluar', conCuerpo('POST', peticion)),
  })

export const useDocumento = (solicitudId: number) =>
  useMutation({
    mutationFn: async (extension: 'pdf' | 'xlsx') => {
      const archivo = await pedirArchivo(`/solicitudes/${solicitudId}/documento.${extension}`)
      guardarArchivo(`plan_de_pagos_solicitud_${solicitudId}.${extension}`, archivo)
    },
  })

export const TAMANO_PAGINA = 20

/** Los filtros van en el cuerpo: lo que se busca (nombre, identificación) no debe quedar en la dirección. */
export function useHistorial(filtros: FiltrosHistorial, pagina: number) {
  const peticion = { ...filtros, pagina, tamano: TAMANO_PAGINA }
  return useQuery({
    queryKey: ['historial', peticion],
    queryFn: () => pedir<PaginaSolicitudes>('/solicitudes/buscar', conCuerpo('POST', peticion)),
    placeholderData: keepPreviousData, // la tabla no desaparece mientras llega la otra página
  })
}

export const useExportarHistorial = () =>
  useMutation({
    mutationFn: async (filtros: FiltrosHistorial) =>
      guardarArchivo('historial_solicitudes.xlsx', await pedirArchivo('/solicitudes/exportar.xlsx', conCuerpo('POST', filtros))),
  })

export const useAjustesAngel = () =>
  useQuery({ queryKey: ['angel', 'ajustes'], queryFn: () => pedir<AjustesAngel>('/agente') })

/** Se consulta de nuevo en cada visita, pero no mientras se conversa. La identificación va en el cuerpo. */
export const useAbrirSolicitud = (acceso: AccesoSolicitud | null) =>
  useQuery({
    queryKey: ['angel', 'solicitud', acceso],
    queryFn: () =>
      pedir<ConversacionAbierta>('/agente/solicitud', conCuerpo('POST', acceso)),
    enabled: acceso !== null,
    retry: reintentarSinRespuesta, // si el servidor respondió, no: gastaría otro intento del bloqueo
    retryDelay: esperaReintento,
    gcTime: 0,
    ...FIJO,
  })

export const useSolicitud = (id: number | null) =>
  useQuery({
    queryKey: ['solicitud', id],
    queryFn: () => pedir<SolicitudDetalle>(`/solicitudes/${id}`),
    enabled: id !== null,
  })

/** Solo responde con la sesión del analista. */
export const useExplicacion = (id: number) =>
  useQuery({
    queryKey: ['explicacion', id],
    queryFn: () => pedir<ExplicacionShap>(`/analista/solicitudes/${id}/explicacion`),
    ...FIJO,
  })

export function useCambiarRequisito(solicitudId: number) {
  const consultas = useQueryClient()
  return useMutation({
    mutationFn: ({ requisitoId, estado }: { requisitoId: number; estado: EstadoRequisito }) =>
      pedir<Requisito>(`/solicitudes/${solicitudId}/requisitos/${requisitoId}`, conCuerpo('PATCH', { estado })),
    onSuccess: (nuevo) =>
      consultas.setQueryData<SolicitudDetalle>(
        ['solicitud', solicitudId],
        (s) => s && { ...s, requisitos: s.requisitos.map((r) => (r.id === nuevo.id ? nuevo : r)) },
      ),
  })
}
