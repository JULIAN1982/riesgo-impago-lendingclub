/**
 * Con «Atrás» o «Adelante», el navegador puede mostrar una copia guardada de la página, con los datos que tenía
 * antes de «Salir». Si eso pasa, se oculta y se carga de nuevo, para que el servidor compruebe la sesión.
 */
export function protegerCopiaGuardada(recargar = () => window.location.reload()) {
  window.addEventListener('pageshow', (e) => {
    if (!e.persisted) return
    document.documentElement.hidden = true
    recargar()
  })
}
