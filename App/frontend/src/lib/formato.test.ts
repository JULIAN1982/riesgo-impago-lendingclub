import { describe, expect, it } from 'vitest'
import { dia, dinero, dineroCorto, fechaHora, leerNumero, medida, mes, multiplicador, numero, porcentaje, porcentajeConSigno, puntos } from './formato'

describe('formato', () => {
  it('escribe números en español de Colombia', () => {
    expect(numero(12000)).toBe('12.000')
    expect(numero(11.5)).toBe('11,5')
    expect(dinero(2245.63)).toBe('$2.245,63')
    expect(dineroCorto(12000)).toBe('$12.000')
    expect(porcentaje(0.17)).toBe('17,0 %')
  })

  it('muestra las fechas en hora de Colombia', () => {
    expect(fechaHora('2026-12-16T03:05:00Z')).toBe('15/12/2026 22:05')
    expect(fechaHora('2026-12-16T05:00:00Z')).toBe('16/12/2026 00:00')
  })

  it('pone el signo a la ganancia esperada', () => {
    expect(porcentajeConSigno(0.006)).toBe('+0,6 %')
    expect(porcentajeConSigno(-0.006)).toBe('−0,6 %')
    expect(porcentajeConSigno(-0.0001)).toBe('0,0 %')
  })

  it('escribe las medidas del modelo y los meses', () => {
    expect(medida(0.70423)).toBe('0,7042')
    expect(dia('2026-12-14')).toBe('14/12/2026')
    expect(mes('2007-06')).toBe('junio de 2007')
  })

  it('escribe los efectos en puntos y como multiplicador', () => {
    expect(puntos(0.232)).toBe('+0,232')
    expect(puntos(-0.07)).toBe('−0,070')
    expect(puntos(-0.0001)).toBe('0,000')
    expect(multiplicador(0.232)).toBe('×1,26')
    expect(multiplicador(-0.232)).toBe('×0,79')
  })

  it.each([
    ['12.000', 12000], ['12000', 12000], ['1.234.567,8', 1234567.8], ['11,5', 11.5], ['11.5', 11.5], [' 702 ', 702],
    ['-3', -3], ['', null], ['abc', null], ['1.2.3', null], ['12,', null], ['1e5', null],
  ])('lee "%s" como %s', (texto, valor) => {
    expect(leerNumero(texto)).toBe(valor)
  })
})
