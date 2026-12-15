/**
 * Al ir a la vista del analista se recuerda cómo estaba el historial, para volver igual.
 * Va en la memoria de consultas y no en la dirección: la búsqueda puede tener un nombre, y al salir se borra.
 */
import { useQueryClient } from '@tanstack/react-query'
import { useLocation, useNavigationType } from 'react-router'
import { SIN_FILTROS, type Filtros } from './filtros'

interface VistaHistorial {
  filtros: Filtros
  pagina: number
  abierta: number | null
}

const CLAVE = ['vista-historial']
const INICIAL: VistaHistorial = { filtros: SIN_FILTROS, pagina: 1, abierta: null }

/** Estado del enlace «Volver al historial». El menú, en cambio, abre el historial limpio. */
export const VOLVER = { volver: true }

export function useVistaHistorial() {
  const consultas = useQueryClient()
  const { state } = useLocation()
  const atras = useNavigationType() === 'POP'
  const guardada = atras || state?.volver ? consultas.getQueryData<VistaHistorial>(CLAVE) : undefined
  return {
    inicial: guardada ?? INICIAL,
    recordar: (vista: VistaHistorial) => {
      consultas.setQueryDefaults(CLAVE, { gcTime: Infinity })
      consultas.setQueryData(CLAVE, vista)
    },
  }
}
