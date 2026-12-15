"""Plan de pagos (sistema francés) y simulación de abonos a capital.

Cada fila se redondea a centavos y la última cuota se ajusta para que el saldo cierre
en 0. Se calcula con Decimal, así que los totales son la suma exacta de las filas.
"""
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.servicios.modelo import calcular_cuota

CERO = Decimal("0.00")


def a_centavos(valor: float | Decimal) -> Decimal:
    return Decimal(str(valor)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class Cuota:
    numero: int
    pago: Decimal  # incluye el abono extra
    interes: Decimal
    abono_capital: Decimal  # incluye el abono extra
    abono_extra: Decimal
    saldo: Decimal


@dataclass(frozen=True)
class Plan:
    cuota: Decimal
    cuotas: list[Cuota]

    @property
    def total_intereses(self) -> Decimal:
        return sum((c.interes for c in self.cuotas), CERO)

    @property
    def total_pagado(self) -> Decimal:
        return sum((c.pago for c in self.cuotas), CERO)


def calcular_plan(monto: float, tasa: float, plazo: int, abono: float = 0, cuota_abono: int | None = None) -> Plan:
    """Plan de pagos. El abono mantiene la cuota y acorta el plazo; nunca supera el saldo."""
    cuota = a_centavos(calcular_cuota(monto, tasa, plazo))
    tasa_mensual = Decimal(str(tasa)) / 1200
    saldo = a_centavos(monto)
    cuotas = []
    for numero in range(1, plazo + 1):
        interes = a_centavos(saldo * tasa_mensual)
        # La última cuota paga todo el saldo, sea unos centavos mayor o menor que las demás
        capital = saldo if numero == plazo else max(CERO, min(cuota - interes, saldo))
        extra = min(a_centavos(abono), saldo - capital) if numero == cuota_abono else CERO
        saldo -= capital + extra
        cuotas.append(Cuota(numero, interes + capital + extra, interes, capital + extra, extra, saldo))
        if saldo == 0:
            break
    return Plan(cuota, cuotas)
