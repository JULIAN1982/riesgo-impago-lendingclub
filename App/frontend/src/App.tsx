import { QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Route, Routes } from 'react-router'
import { crearClienteConsultas } from '@/api/sesion'
import { Encabezado } from '@/components/layout/Encabezado'
import { ElegirRolEnDemo, ExigirSesion } from '@/components/layout/ExigirSesion'
import { FranjaDemo } from '@/components/layout/FranjaDemo'
import { PaginaAcerca } from '@/paginas/acerca/PaginaAcerca'
import { PaginaAgente } from '@/paginas/agente/PaginaAgente'
import { PaginaAnalista } from '@/paginas/analista/PaginaAnalista'
import { PaginaEvaluar } from '@/paginas/evaluar/PaginaEvaluar'
import { PaginaHistorial } from '@/paginas/historial/PaginaHistorial'
import { PaginaNoEncontrada } from '@/paginas/PaginaNoEncontrada'

const clienteConsultas = crearClienteConsultas()

export default function App() {
  return (
    <QueryClientProvider client={clienteConsultas}>
      <BrowserRouter>
        <FranjaDemo />
        <Encabezado />
        <main className="mx-auto flex max-w-[1280px] flex-col gap-5 p-6">
          <Routes>
            <Route element={<ExigirSesion />}>
              <Route path="/" element={<PaginaEvaluar />} />
              <Route path="/historial" element={<PaginaHistorial />} />
              <Route path="/analista/solicitudes/:id" element={<PaginaAnalista />} />
            </Route>
            <Route element={<ElegirRolEnDemo />}>
              <Route path="/agente" element={<PaginaAgente />} />
            </Route>
            <Route path="/acerca" element={<PaginaAcerca />} />
            <Route path="*" element={<PaginaNoEncontrada />} />
          </Routes>
        </main>
      </BrowserRouter>
    </QueryClientProvider>
  )
}
