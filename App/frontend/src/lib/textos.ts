import type { Decision, EstadoRequisito, Modo, RolDemo } from '@/api/tipos'

export const NOMBRE_MODO: Record<Modo, string> = {
  cliente_lc: 'Cliente LendingClub',
  solicitud_nueva: 'Solicitud nueva',
}

export const NOMBRE_ROL: Record<RolDemo, string> = { asesor: 'Asesor', analista: 'Analista', cliente: 'Cliente' }

export const NOMBRE_ESTADO: Record<EstadoRequisito, string> = {
  pendiente: 'Pendiente',
  completo: 'Completo',
  en_espera: 'En espera',
}

/** En la vista del analista se habla de la solicitud en tercera persona. Los demás mensajes los da el servidor. */
export const MENSAJE_ANALISTA: Record<Decision, string> = {
  Aprobar: 'La solicitud fue aprobada. Para el desembolso falta:',
  Revisar: 'La solicitud está en revisión manual. Para que un analista la cierre falta:',
  Rechazar: 'La solicitud no cumple la política de crédito en este momento. El solicitante puede volver a solicitar en 90 días.',
}

/** Datos del cliente en solicitudes anteriores a esos campos. */
export const SIN_DATO = 'No registrado'
