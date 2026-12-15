import type { ComponentProps } from 'react'
import { Link } from 'react-router'
import type { AccesoSolicitud, SolicitudResumen } from '@/api/tipos'

type Props = Omit<ComponentProps<typeof Link>, 'to' | 'state'> & { solicitud?: SolicitudResumen }

/**
 * Abre ÁNGEL con la solicitud. Va solo el número, que sin una sesión no abre nada: así, después de «Salir»,
 * el botón «Atrás» del navegador no vuelve a mostrar los datos del cliente.
 */
export function EnlaceAngel({ solicitud: s, ...resto }: Props) {
  const acceso: AccesoSolicitud | null = s ? { solicitud_id: s.id, identificacion: null } : null
  return <Link to="/agente" state={acceso} {...resto} />
}
