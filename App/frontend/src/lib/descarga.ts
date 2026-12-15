export function guardarArchivo(nombre: string, contenido: Blob): void {
  const url = URL.createObjectURL(contenido)
  const enlace = document.createElement('a')
  enlace.href = url
  enlace.download = nombre
  enlace.click()
  // Algunos navegadores leen la URL después del clic
  setTimeout(() => URL.revokeObjectURL(url), 10_000)
}
