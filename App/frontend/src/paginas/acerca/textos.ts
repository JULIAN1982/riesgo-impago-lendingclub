import type { NombreConjunto } from '@/api/tipos'

export const NOMBRE_CONJUNTO: Record<NombreConjunto, string> = {
  entrenamiento: 'Entrenamiento',
  validacion: 'Validación',
  prueba: 'Prueba',
}

export const USO_CONJUNTO: Record<NombreConjunto, string> = {
  entrenamiento: 'Con estos préstamos aprendió el modelo.',
  validacion: 'Sirvieron para elegir el modelo y ajustar la PD.',
  prueba: 'Se reservaron para medir el resultado una sola vez.',
}
