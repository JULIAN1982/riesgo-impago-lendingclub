import { ChevronDown } from 'lucide-react'
import { usePlanPagos } from '@/api/consultas'
import type { Formulario, Modo } from '@/api/tipos'
import { Indicador } from '@/components/comunes/Indicador'
import { Tarjeta } from '@/components/comunes/Tarjeta'
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from '@/components/ui/collapsible'
import { dinero, leerNumero, porcentaje } from '@/lib/formato'
import { useRetraso } from '@/lib/useRetraso'
import { CampoEntrada } from './CampoEntrada'
import { SECCIONES, SUBGRADOS, esTasaDeLaEntidad, leerCredito, nombreDeCampo, sinConsultas, type Campo, type Valores } from './modelo'

interface Props {
  campos: Campo[]
  opciones: Formulario['opciones']
  modo: Modo
  valores: Valores
  avanzadosAbiertos: boolean
  onAvanzados: (abiertos: boolean) => void
}

const OPCIONES_SUBGRADO = SUBGRADOS.map((s) => ({ valor: s, nombre_es: s, nombre_en: s }))
const TITULO = 'text-base font-semibold'

/** Cuota calculada por el backend, para no repetir la fórmula en el navegador. */
function CuotaEstimada({ valores }: { valores: Valores }) {
  const credito = leerCredito(valores)
  const monto = useRetraso(credito?.monto)
  const tasa = useRetraso(credito?.tasa)
  const { data: plan } = usePlanPagos(monto && tasa ? { monto, tasa } : null)

  const ingreso = leerNumero(valores.annual_inc ?? '')
  // Mientras llega el plan del monto y la tasa actuales no se muestra la cuota anterior
  const cuota = plan && plan.monto === credito?.monto && plan.tasa === credito.tasa ? plan.cuota : null
  return (
    <div className="mt-3.5 grid gap-3 sm:grid-cols-2">
      <Indicador titulo="Cuota mensual estimada" valor={cuota === null ? '—' : dinero(cuota)} />
      <Indicador
        titulo="Cuota / ingreso mensual"
        valor={cuota === null || !ingreso || ingreso < 0 ? '—' : porcentaje(cuota / (ingreso / 12))}
      />
    </div>
  )
}

export function FormularioSolicitud({ campos, opciones, modo, valores, avanzadosAbiertos, onAvanzados }: Props) {
  const avanzados = campos.filter((c) => c.avanzado)

  const mostrar = (clave: string) => {
    const campo = campos.find((c) => c.clave === clave)
    if (!campo?.modos.includes(modo)) return null
    return (
      <CampoEntrada
        key={clave}
        campo={campo}
        opciones={clave === 'sub_grade' ? OPCIONES_SUBGRADO : opciones[clave]}
        nombre={nombreDeCampo(campo, modo)}
        nota={esTasaDeLaEntidad(campo, modo) ? 'La fija la entidad (asesor o analista), no el solicitante.' : undefined}
        deshabilitado={clave === 'mths_since_recent_inq' && sinConsultas(valores)}
      />
    )
  }

  return (
    <>
      <Tarjeta aria-labelledby="titulo-cliente">
        <h2 id="titulo-cliente" className={TITULO}>0. Datos del cliente</h2>
        <p className="mt-1 mb-4 text-[13px] text-muted-foreground">Identifican la solicitud. No entran al modelo ni cambian la PD.</p>
        <p className="mb-4 rounded-lg border border-[#fcd34d] bg-[#fffbeb] p-3 text-[13px] leading-normal text-[#78350f]">
          <strong className="font-semibold">Usa solo datos ficticios.</strong> Esta es una demostración académica: no escribas el nombre ni la identificación de personas reales.
        </p>
        <div className="grid items-start gap-3.5 sm:grid-cols-2 [&>:last-child]:sm:col-span-2">{SECCIONES.cliente.map(mostrar)}</div>
      </Tarjeta>

      <Tarjeta aria-labelledby="titulo-credito">
        <h2 id="titulo-credito" className={TITULO}>1. Datos del crédito</h2>
        <p className="mt-1 mb-4 text-[13px] text-muted-foreground">Plazo fijo: 36 meses</p>
        <div className="grid items-start gap-3.5 sm:grid-cols-2">{SECCIONES.credito.map(mostrar)}</div>
      </Tarjeta>

      <Tarjeta aria-labelledby="titulo-ingresos">
        <h2 id="titulo-ingresos" className={`${TITULO} mb-4`}>2. Ingresos y capacidad de pago</h2>
        <div className="grid items-start gap-3.5 sm:grid-cols-3">{SECCIONES.ingresos.map(mostrar)}</div>
        <CuotaEstimada valores={valores} />
      </Tarjeta>

      <Tarjeta aria-labelledby="titulo-perfil">
        <h2 id="titulo-perfil" className={`${TITULO} mb-4`}>3. Perfil crediticio</h2>
        <div className="grid items-start gap-3.5 sm:grid-cols-2 lg:grid-cols-3">{SECCIONES.perfil.map(mostrar)}</div>
        <Collapsible open={avanzadosAbiertos} onOpenChange={onAvanzados}>
          <CollapsibleTrigger
            type="button"
            className="mt-4 flex min-h-11 w-full items-center justify-between gap-2 rounded-lg border border-dashed border-input bg-[#fafafa] px-3.5 text-left text-sm text-[#3f3f46] [&[data-state=open]>svg]:rotate-180"
          >
            Datos de buró avanzados · {avanzados.length} campos con valores típicos
            <ChevronDown aria-hidden="true" className="size-4 shrink-0 transition-transform" />
          </CollapsibleTrigger>
          <CollapsibleContent className="mt-4 grid items-end gap-3.5 sm:grid-cols-2 lg:grid-cols-3">
            {avanzados.map((c) => mostrar(c.clave))}
          </CollapsibleContent>
        </Collapsible>
      </Tarjeta>
    </>
  )
}
