import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { FormProvider, useForm, useWatch } from 'react-hook-form'
import { ErrorApi } from '@/api/cliente'
import { useCasosEjemplo, useEvaluar, useFormulario, usePolitica } from '@/api/consultas'
import type { Formulario, Modo, Politica } from '@/api/tipos'
import { PanelResultado } from '@/components/comunes/PanelResultado'
import { QueFalta } from '@/components/comunes/QueFalta'
import { Tarjeta } from '@/components/comunes/Tarjeta'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { NOMBRE_MODO } from '@/lib/textos'
import { BannerAngel } from './BannerAngel'
import { FormularioSolicitud } from './formulario/FormularioSolicitud'
import {
  claveDeError,
  crearEsquema,
  crearPeticion,
  prepararCampos,
  valoresDeCaso,
  valoresIniciales,
  type Valores,
} from './formulario/modelo'
import { PlanPagos } from './PlanPagos'

export function PaginaEvaluar() {
  const formulario = useFormulario()
  const politica = usePolitica()
  const error = formulario.error ?? politica.error

  if (error) {
    const reintentar = () => {
      void formulario.refetch()
      void politica.refetch()
    }
    return (
      <Tarjeta role="alert">
        <p className="text-sm">{error.message}</p>
        <Button variant="outline" className="mt-3 h-10 px-4" onClick={reintentar}>
          Reintentar
        </Button>
      </Tarjeta>
    )
  }
  if (!formulario.data || !politica.data) {
    return <p role="status" className="text-sm text-muted-foreground">Cargando formulario…</p>
  }
  return <Evaluacion formulario={formulario.data} politica={politica.data} />
}

function Evaluacion({ formulario, politica }: { formulario: Formulario; politica: Politica }) {
  const [campos] = useState(() => prepararCampos(formulario.campos))
  const [modo, setModo] = useState<Modo>('cliente_lc')
  const [avanzadosAbiertos, setAvanzadosAbiertos] = useState(false)
  const [siguienteCaso, setSiguienteCaso] = useState(0)
  const [casoCargado, setCasoCargado] = useState<string | null>(null)
  const casos = useCasosEjemplo()
  const evaluar = useEvaluar()
  const form = useForm<Valores>({
    defaultValues: valoresIniciales(campos),
    resolver: zodResolver(crearEsquema(campos, modo)),
  })
  const valores = useWatch({ control: form.control }) as Valores

  const abrirSiHayErrorAvanzado = (claves: string[]) => {
    if (campos.some((c) => c.avanzado && claves.includes(c.clave))) setAvanzadosAbiertos(true)
  }

  const mostrarErroresDelServidor = (error: Error) => {
    if (!(error instanceof ErrorApi)) return
    const claves = error.campos.map((e) => claveDeError(e.campo))
    error.campos.forEach((e, i) => {
      if (campos.some((c) => c.clave === claves[i])) form.setError(claves[i], { message: e.mensaje })
    })
    abrirSiHayErrorAvanzado(claves)
  }

  const calcular = form.handleSubmit(
    (validos) => evaluar.mutate(crearPeticion(campos, modo, validos), { onError: mostrarErroresDelServidor }),
    (errores) => abrirSiHayErrorAvanzado(Object.keys(errores)),
  )

  const cambiarModo = (nuevo: string) => {
    setModo(nuevo as Modo)
    form.clearErrors()
    evaluar.reset() // el resultado era del otro modelo
  }

  const llenar = (nuevos: Valores, caso: string | null) => {
    form.reset(nuevos)
    setCasoCargado(caso)
    evaluar.reset()
  }

  const cargarCaso = () => {
    if (!casos.data?.length) return
    const caso = casos.data[siguienteCaso % casos.data.length]
    llenar(valoresDeCaso(campos, caso), caso.id)
    setSiguienteCaso(siguienteCaso + 1)
  }

  const resultado = evaluar.data
  const desactualizado =
    resultado !== undefined && JSON.stringify(crearPeticion(campos, modo, valores)) !== JSON.stringify(evaluar.variables)

  return (
    <FormProvider {...form}>
      <Tabs value={modo} onValueChange={cambiarModo} className="gap-5">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold">Evaluar solicitud de crédito</h1>
            <p className="mt-1 text-sm text-muted-foreground">
              Ingresa los datos del solicitante para estimar su probabilidad de impago y la decisión sugerida.
            </p>
          </div>
          <TabsList aria-label="Tipo de evaluación" className="gap-1 bg-border p-1 group-data-horizontal/tabs:h-auto">
            {Object.entries(NOMBRE_MODO).map(([valor, texto]) => (
              <TabsTrigger
                key={valor}
                value={valor}
                className="h-9 px-3.5 font-normal text-[#3f3f46] data-active:bg-card data-active:font-medium"
              >
                {texto}
              </TabsTrigger>
            ))}
          </TabsList>
        </div>

        {/* Los dos modos comparten el formulario y sus datos: solo cambia el panel activo */}
        <TabsContent value={modo} tabIndex={-1} className="flex flex-wrap items-start gap-5">
          <form
            aria-label="Solicitud"
            noValidate
            onSubmit={calcular}
            className="flex min-w-0 flex-[999_1_560px] flex-col gap-4"
          >
            <FormularioSolicitud
              campos={campos}
              opciones={formulario.opciones}
              modo={modo}
              valores={valores}
              avanzadosAbiertos={avanzadosAbiertos}
              onAvanzados={setAvanzadosAbiertos}
            />
            <div className="flex flex-wrap items-center gap-2.5">
              <Button type="submit" disabled={evaluar.isPending} className="h-11 px-[22px] text-[15px] font-semibold">
                {evaluar.isPending ? 'Calculando…' : 'Calcular PD'}
              </Button>
              <Button
                type="button"
                variant="outline"
                disabled={!casos.data}
                onClick={cargarCaso}
                className="h-11 border-input bg-card px-[18px] font-normal"
              >
                Cargar caso de ejemplo
              </Button>
              <Button
                type="button"
                variant="ghost"
                onClick={() => llenar(valoresIniciales(campos), null)}
                className="h-11 px-[18px] font-normal text-muted-foreground"
              >
                Limpiar
              </Button>
              {casoCargado && <span className="text-xs text-muted-foreground">Caso {casoCargado} cargado</span>}
            </div>
            {Object.keys(form.formState.errors).length > 0 && (
              <p role="alert" className="text-sm text-destructive">Revisa los campos marcados antes de calcular.</p>
            )}
            {evaluar.error && <p role="alert" className="text-sm text-destructive">{evaluar.error.message}</p>}
          </form>

          <aside aria-label="Resultado de la evaluación" aria-live="polite" className="flex min-w-0 flex-[1_1_380px] flex-col gap-4">
            {resultado ? (
              <>
                {desactualizado && (
                  <p className="rounded-[10px] border bg-card p-3 text-[13px] text-muted-foreground">
                    Cambiaste datos después de este resultado. Vuelve a calcular para actualizarlo.
                  </p>
                )}
                <PanelResultado resultado={resultado} politica={politica} />
                <QueFalta mensaje={resultado.mensaje} requisitos={resultado.requisitos} />
              </>
            ) : (
              <Tarjeta>
                <h2 className="text-base font-semibold">Resultado</h2>
                <p className="mt-1 text-[13px] text-muted-foreground">
                  Completa el formulario y presiona «Calcular PD» para ver la probabilidad de impago, la decisión y el plan de pagos.
                </p>
              </Tarjeta>
            )}
          </aside>
        </TabsContent>
      </Tabs>

      {resultado && <PlanPagos solicitudId={resultado.id} monto={resultado.monto} tasa={resultado.tasa} />}
      <BannerAngel solicitud={resultado} />
    </FormProvider>
  )
}
