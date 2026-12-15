import { expect, it, vi } from 'vitest'
import { protegerCopiaGuardada } from './alRestaurar'

it('oculta y recarga solo las páginas que el navegador restaura de su copia', () => {
  const recargar = vi.fn()
  protegerCopiaGuardada(recargar)
  window.dispatchEvent(new PageTransitionEvent('pageshow', { persisted: false }))
  expect(recargar).not.toHaveBeenCalled()
  expect(document.documentElement.hidden).toBe(false)

  window.dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true }))
  expect(recargar).toHaveBeenCalledOnce()
  expect(document.documentElement.hidden).toBe(true)
  document.documentElement.hidden = false
})
