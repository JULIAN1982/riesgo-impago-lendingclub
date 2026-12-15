import { useEffect, useState } from 'react'

/** Devuelve el valor cuando deja de cambiar, para no consultar al servidor con cada tecla. */
export function useRetraso<T>(valor: T, ms = 350): T {
  const [estable, setEstable] = useState(valor)
  useEffect(() => {
    const espera = setTimeout(() => setEstable(valor), ms)
    return () => clearTimeout(espera)
  }, [valor, ms])
  return estable
}
