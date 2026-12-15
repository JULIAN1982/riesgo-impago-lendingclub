import { FileSpreadsheet, FileText } from 'lucide-react'
import { useDocumento } from '@/api/consultas'
import { Button } from '@/components/ui/button'

const FORMATOS = [
  { extension: 'pdf', texto: 'Descargar PDF', Icono: FileText },
  { extension: 'xlsx', texto: 'Descargar Excel', Icono: FileSpreadsheet },
] as const

/** Documento del crédito; lo genera el backend con los datos guardados de la solicitud. */
export function DescargaDocumento({ solicitudId }: { solicitudId: number }) {
  const documento = useDocumento(solicitudId)

  return (
    <div className="flex flex-col gap-1.5">
      <div className="flex flex-wrap gap-2.5">
        {FORMATOS.map(({ extension, texto, Icono }) => (
          <Button
            key={extension}
            type="button"
            variant="outline"
            disabled={documento.isPending}
            onClick={() => documento.mutate(extension)}
            className="h-10 border-input bg-card px-4 font-normal"
          >
            <Icono aria-hidden="true" />
            {texto}
          </Button>
        ))}
      </div>
      {documento.error && <p role="alert" className="text-xs text-destructive">{documento.error.message}</p>}
    </div>
  )
}
