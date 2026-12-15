export function Indicador({ titulo, valor }: { titulo: string; valor: string }) {
  return (
    <div className="rounded-lg bg-muted px-3.5 py-2.5">
      <div className="text-xs text-muted-foreground">{titulo}</div>
      <div className="text-lg font-semibold">{valor}</div>
    </div>
  )
}
