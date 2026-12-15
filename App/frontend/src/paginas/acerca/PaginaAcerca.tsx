import { useId, type ReactNode } from 'react'
import { useAcercaModelo, usePolitica } from '@/api/consultas'
import { useSesion } from '@/api/sesion'
import type { AcercaModelo, Politica } from '@/api/tipos'
import { Indicador } from '@/components/comunes/Indicador'
import { Tarjeta } from '@/components/comunes/Tarjeta'
import { Button } from '@/components/ui/button'
import { medida, mes, numero, porcentaje } from '@/lib/formato'
import { NOMBRE_MODO } from '@/lib/textos'
import { DetalleTecnico } from './DetalleTecnico'
import { GraficoBandas } from './GraficoBandas'
import { NOMBRE_CONJUNTO, USO_CONJUNTO } from './textos'

function Seccion({ titulo, children }: { titulo: string; children: ReactNode }) {
  const id = useId()
  return (
    <Tarjeta aria-labelledby={id} className="flex flex-col gap-3.5 text-sm leading-relaxed">
      <h2 id={id} className="text-base font-semibold">{titulo}</h2>
      {children}
    </Tarjeta>
  )
}

const Lista = ({ children }: { children: ReactNode }) => <ul className="flex list-disc flex-col gap-1.5 pl-5">{children}</ul>

/** Pública: no muestra cuánto influye cada dato ni la economía por grado. */
export function PaginaAcerca() {
  const modelo = useAcercaModelo()
  const politica = usePolitica()
  const error = modelo.error ?? politica.error
  return (
    <>
      <div>
        <h1 className="text-2xl font-bold">Acerca del modelo</h1>
        <p className="mt-1 text-sm text-muted-foreground">Qué hace, con qué datos se construyó, qué tan bien funciona y cuáles son sus límites.</p>
      </div>
      {error && (
        <Tarjeta role="alert">
          <p className="text-sm">{error.message}</p>
          <Button
            variant="outline"
            className="mt-3 h-10 px-4"
            onClick={() => {
              if (modelo.error) void modelo.refetch()
              if (politica.error) void politica.refetch()
            }}
          >
            Reintentar
          </Button>
        </Tarjeta>
      )}
      {!error && !(modelo.data && politica.data) && <p role="status" className="text-sm text-muted-foreground">Cargando información del modelo…</p>}
      {!error && modelo.data && politica.data && <Contenido modelo={modelo.data} politica={politica.data} />}
    </>
  )
}

function Contenido({ modelo: m, politica }: { modelo: AcercaModelo; politica: Politica }) {
  const demo = useSesion().data?.demo
  const principal = m.modelos.find((x) => x.modo === 'cliente_lc')!
  const nueva = m.modelos.find((x) => x.modo === 'solicitud_nueva')!
  const peor = m.bandas.at(-1)!
  const aciertos = numero(Math.round(principal.metricas.auc * 100))
  const margen = porcentaje(politica.margen_revision, 0)
  const aprobadas = porcentaje(m.mejora_revisiones_aprobadas.valor)
  const rechazadas = porcentaje(m.mejora_revisiones_rechazadas.valor)

  return (
    <>
      <div className="grid items-start gap-5 lg:grid-cols-2">
        <Seccion titulo="Qué hace">
          <p>
            Estima la <strong>probabilidad de impago (PD)</strong>: qué tan probable es que un préstamo a 36 meses no se pague.
            Una PD de 10 % significa que, de cada 100 préstamos parecidos, se espera que unos 10 no se paguen.
          </p>
          <p>Hay dos modelos, según el tipo de evaluación:</p>
          <Lista>
            <li><strong>{NOMBRE_MODO.cliente_lc}:</strong> usa también el subgrado que LendingClub le asignó al cliente.</li>
            <li><strong>{NOMBRE_MODO.solicitud_nueva}:</strong> no necesita subgrado.</li>
          </Lista>
        </Seccion>

        <Seccion titulo="Con qué datos se construyó">
          <p>Con préstamos reales de LendingClub a 36 meses que ya habían terminado, separados por fecha:</p>
          <dl className="flex flex-col gap-2">
            {m.conjuntos.map((c) => (
              <div key={c.nombre} className="rounded-lg bg-muted px-3.5 py-2.5 text-[13px]">
                <dt className="font-semibold">{NOMBRE_CONJUNTO[c.nombre]} · {numero(c.prestamos)} préstamos</dt>
                <dd className="text-muted-foreground">De {mes(c.desde)} a {mes(c.hasta)}. {USO_CONJUNTO[c.nombre]}</dd>
              </div>
            ))}
          </dl>
          <p>
            Usa tres grupos de datos: las condiciones del crédito, los ingresos y la capacidad de pago, y el historial en el buró
            de crédito. <strong>El nombre y la identificación no entran al modelo.</strong>
          </p>
        </Seccion>
      </div>

      <Seccion titulo="Qué tan bien funciona">
        <div className="grid gap-x-8 gap-y-6 lg:grid-cols-2">
          <div className="flex flex-col gap-3.5">
            <h3 className="font-semibold">
              {NOMBRE_MODO.cliente_lc} <span className="font-normal text-muted-foreground">· medido en la prueba</span>
            </h3>
            <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3">
              <Indicador titulo="PD media" valor={porcentaje(principal.metricas.pd_media, 2)} />
              <Indicador titulo="Impago real" valor={porcentaje(principal.metricas.impago_real, 2)} />
              <Indicador titulo="AUC" valor={medida(principal.metricas.auc)} />
            </div>
            <p>
              El nivel de riesgo que calcula es muy cercano al que ocurrió. Y si se compara un préstamo que no se pagó con uno que
              sí, el modelo le asigna la PD más alta al que no se pagó en unos {aciertos} de cada 100 casos; al azar serían 50. Eso mide la AUC.
            </p>
            <h3 className="mt-1 font-semibold">
              {NOMBRE_MODO.solicitud_nueva} <span className="font-normal text-muted-foreground">· medido en la validación</span>
            </h3>
            <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3">
              <Indicador titulo="PD media" valor={porcentaje(nueva.metricas.pd_media, 2)} />
              <Indicador titulo="Impago real" valor={porcentaje(nueva.metricas.impago_real, 2)} />
              <Indicador titulo="AUC" valor={medida(nueva.metricas.auc)} />
            </div>
            <p className="text-muted-foreground">
              Los dos modelos se midieron con préstamos de periodos distintos, así que sus cifras no se comparan directamente.
            </p>
          </div>
          <div className="flex flex-col gap-3.5">
            <GraficoBandas bandas={m.bandas} />
            <p className="text-[13px] text-muted-foreground">
              Modelo de {NOMBRE_MODO.cliente_lc}, en la prueba. El impago real sube de la banda A a la E: el modelo ordena bien el riesgo.
            </p>
          </div>
        </div>
      </Seccion>

      <Seccion titulo="Cómo se decide">
        <p>
          La PD no decide sola. Con ella y el grado del crédito se calcula la <strong>ganancia esperada</strong>: lo que se ganaría
          si el préstamo se paga y lo que se perdería si no, cada uno según su probabilidad, con un costo operativo de {porcentaje(politica.costo_operativo, 0)} del monto.
          En la prueba, la política habría decidido así:
        </p>
        <dl className="grid gap-2.5 sm:grid-cols-3">
          {[
            { nombre: 'Aprobar', valor: m.decisiones.Aprobar, regla: `Ganancia esperada de +${margen} o más` },
            { nombre: 'Revisar', valor: m.decisiones.Revisar, regla: `Entre −${margen} y +${margen}: la cierra un analista` },
            { nombre: 'Rechazar', valor: m.decisiones.Rechazar, regla: `Ganancia esperada de −${margen} o menos` },
          ].map((d) => (
            <div key={d.nombre} className="rounded-lg bg-muted px-3.5 py-2.5">
              <dt className="text-xs text-muted-foreground">{d.nombre}</dt>
              <dd className="text-lg font-semibold">{porcentaje(d.valor)}</dd>
              <dd className="text-xs text-muted-foreground">{d.regla}</dd>
            </div>
          ))}
        </dl>
        <p>
          Frente a aprobar todos los préstamos de la prueba, la política mejora la ganancia entre <strong>{rechazadas} y {aprobadas}</strong>.
          La diferencia depende de qué pase con las solicitudes en revisión: {rechazadas} si se rechazan todas y {aprobadas} si se aprueban todas.
        </p>
      </Seccion>

      <div className="grid items-start gap-5 lg:grid-cols-2">
        <Seccion titulo="Límites">
          <Lista>
            <li>Es un proyecto académico y la aplicación usa solo datos ficticios. No otorga créditos reales.</li>
            <li>Solo sirve para préstamos individuales a 36 meses. Se construyó con préstamos de Estados Unidos, de 2007 a 2015.</li>
            <li>Aprendió de préstamos que ya se habían otorgado, no de solicitudes rechazadas.</li>
            <li>No está validado para Colombia ni para años recientes.</li>
            <li>
              En la banda {peor.nombre}, la de mayor riesgo, el impago real superó a la PD: {porcentaje(peor.impago_real)} frente a {porcentaje(peor.pd_media)}.
            </li>
            <li>En {NOMBRE_MODO.solicitud_nueva}, el grado se deduce de la tasa de interés porque no hay subgrado.</li>
            <li>En modo demostración, la aplicación funciona sin claves. La versión de producción las activa con una variable de configuración.</li>
          </Lista>
        </Seccion>
        <Seccion titulo="Privacidad">
          <Lista>
            <li>El nombre y la identificación solo sirven para reconocer la solicitud. No cambian la PD.</li>
            {demo === true && (
              <li>
                En esta demostración, cualquier persona puede entrar como asesor o analista y ver todas las solicitudes, porque no se
                piden claves. Por eso solo debe tener datos ficticios.
              </li>
            )}
            {demo === false && <li>Las solicitudes solo las ven el asesor y el analista, que entran con su clave.</li>}
            <li>El cliente consulta su solicitud en ÁNGEL con el número de solicitud y su identificación.</li>
            <li>
              El nombre y la identificación de la solicitud no se envían a ÁNGEL. Lo que escribas en el chat sí se procesa en un
              servicio externo de inteligencia artificial: no escribas datos personales.
            </li>
            <li>Al solicitante no se le muestra cuánto influye cada dato en la PD, para evitar que se manipulen los datos.</li>
          </Lista>
        </Seccion>
      </div>

      <DetalleTecnico modelo={m} />
    </>
  )
}
