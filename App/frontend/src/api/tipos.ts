/** Contrato con el backend (CLAUDE.md, sección 10). */

export type Modo = 'cliente_lc' | 'solicitud_nueva'
export type Banda = 'A' | 'B' | 'C' | 'D' | 'E'
export type Decision = 'Aprobar' | 'Revisar' | 'Rechazar'
export type EstadoRequisito = 'pendiente' | 'completo' | 'en_espera'
export type DatosSolicitud = Record<string, string | number | null>

export interface CampoFormulario {
  seccion: string
  nombre_es: string
  nombre_en: string
  variables: string[]
  origen: string
  control: string
  rango_texto: string
  rango_min: number | null
  rango_max: number | null
  por_defecto: number | string | null
  obligatorio: boolean
  modos: Modo[]
  notas: string | null
}

export interface Opcion {
  valor: string
  nombre_es: string
  nombre_en: string
}

export interface Formulario {
  campos: CampoFormulario[]
  opciones: Record<string, Opcion[]>
}

export interface Politica {
  bandas: { nombre: Banda; pd_min: number; pd_max: number }[]
  margen_revision: number
  costo_operativo: number
  pd_media: Record<Modo, number>
}

export interface DatosCliente {
  identificacion: string
  nombre: string
  autorizacion_datos: boolean
}

export interface CasoEjemplo {
  id: string
  cliente: DatosCliente
  monto: number
  tasa: number
  datos: DatosSolicitud
}

export interface PeticionEvaluar {
  cliente: DatosCliente
  modo: Modo
  monto: number
  tasa: number
  datos: DatosSolicitud
}

export interface Requisito {
  id: number
  nombre: string
  estado: EstadoRequisito
  fecha_actualizacion: string
}

/** Los datos del cliente son null en solicitudes anteriores a esos campos. */
export interface SolicitudResumen {
  id: number
  fecha: string
  cliente_identificacion: string | null
  cliente_nombre: string | null
  autorizacion_datos: boolean | null
  fecha_autorizacion: string | null
  modo: Modo
  proposito: string | null // en español
  monto: number
  tasa: number
  cuota: number
  pd: number
  banda: Banda
  grado: string
  grado_deducido: boolean
  decision: Decision
  ganancia_esperada: number
  version_modelo: string
}

export interface SolicitudEvaluada extends SolicitudResumen {
  mensaje: string
  aviso: string | null
  requisitos: Requisito[]
}

export interface SolicitudDetalle extends SolicitudEvaluada {
  entrada: DatosSolicitud
}

/** De todas las solicitudes filtradas; las proporciones son null si no hay ninguna. */
export interface IndicadoresHistorial {
  total: number
  pd_promedio: number | null
  aprobadas: number | null
  en_revision: number | null
  rechazadas: number | null
}

export interface PaginaSolicitudes {
  total: number
  pagina: number
  tamano: number
  indicadores: IndicadoresHistorial
  elementos: SolicitudResumen[]
}

export interface PlanPagos {
  monto: number
  tasa: number
  plazo: number
  cuota: number
  total_intereses: number
  total_pagado: number
  cuotas: { numero: number; pago: number; interes: number; abono_capital: number; saldo: number }[]
}

export interface AjustesAngel {
  disponible: boolean
  max_caracteres: number
}

/** La identificación es null solo en solicitudes anteriores a ese campo. */
export interface AccesoSolicitud {
  solicitud_id: number
  identificacion: string | null
}

export interface MensajeAngel {
  rol: 'usuario' | 'angel'
  contenido: string
}

export interface ConversacionAbierta {
  solicitud: SolicitudEvaluada
  conversacion_id: string | null
  mensajes: MensajeAngel[]
}

/** Solo para la vista del analista. `contribucion` y `base` están en logit calibrado. */
export interface ContribucionShap {
  variable: string
  nombre_es: string
  nombre_en: string
  valor: number | string | null
  contribucion: number
}

export interface ExplicacionShap {
  solicitud_id: number
  modo: Modo
  version_modelo: string
  pd: number
  escala: string
  base: number
  contribuciones: ContribucionShap[]
}

export type NombreConjunto = 'entrenamiento' | 'validacion' | 'prueba'
export type Metrica = 'auc' | 'gini' | 'ks' | 'brier' | 'ece' | 'pd_media' | 'impago_real'
type Intervalo = [number, number]

export interface ModeloEvaluado {
  modo: Modo
  version: string
  conjunto: NombreConjunto // dónde se midió
  metricas: Record<Metrica, number>
  ic95: Record<Metrica, Intervalo> | null
}

export interface BandaEvaluada {
  nombre: Banda
  prestamos: number
  pd_media: number
  impago_real: number
}

/** Para «Acerca del modelo»: es pública y no trae pesos por variable. */
export interface AcercaModelo {
  fecha_evaluacion: string
  repeticiones_bootstrap: number
  conjuntos: { nombre: NombreConjunto; desde: string; hasta: string; prestamos: number }[]
  modelos: ModeloEvaluado[]
  bandas: BandaEvaluada[]
  decisiones: Record<Decision, number>
  mejora_revisiones_aprobadas: { valor: number; ic95: Intervalo }
  mejora_revisiones_rechazadas: { valor: number; ic95: Intervalo }
  versiones: Record<string, string>
}

/** Solo lleva los filtros que se usan. */
export interface FiltrosHistorial {
  busqueda?: string
  desde?: string
  hasta?: string
  modo?: Modo
  decision?: Decision
  banda?: Banda
}

export type RolDemo = 'asesor' | 'analista' | 'cliente'

export interface Sesion {
  rol: 'asesor' | 'analista' | null
  expira: string | null
  demo: boolean // se entra eligiendo un rol, sin clave
}
