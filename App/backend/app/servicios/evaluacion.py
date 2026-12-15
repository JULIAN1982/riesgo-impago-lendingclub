"""Evaluación de una solicitud: PD, banda, grado, decisión y cuota."""
from dataclasses import dataclass
from typing import Any

from app.servicios.modelo import Modo, ServicioModelo, calcular_cuota
from app.servicios.politica import aplicar_politica, calcular_banda, deducir_grado, grado_desde_subgrado


@dataclass(frozen=True)
class Evaluacion:
    entrada: dict[str, Any]
    pd: float
    banda: str
    grado: str
    decision: str
    ganancia_esperada: float
    cuota: float


def aviso_tasa(modo: Modo, tasa: float, servicio: ServicioModelo) -> str | None:
    """Aviso de tasa fuera de rango; solo aplica cuando el grado se deduce de la tasa."""
    return deducir_grado(tasa, servicio.tasa_a_grado).aviso if modo is Modo.SOLICITUD_NUEVA else None


def evaluar(modo: Modo, datos: dict[str, Any], monto: float, tasa: float, servicio: ServicioModelo) -> Evaluacion:
    cuota = calcular_cuota(monto, tasa)
    entrada = {**datos, "loan_amnt": monto, "int_rate": tasa, "installment": cuota}
    if modo is Modo.CLIENTE_LC:
        grado = grado_desde_subgrado(datos["sub_grade"])
    else:
        entrada.pop("sub_grade", None)  # este modo no usa el subgrado
        grado = deducir_grado(tasa, servicio.tasa_a_grado).grado

    pd_valor = servicio.calcular_pd(modo, entrada)
    resultado = aplicar_politica(pd_valor, grado, servicio.politica)
    return Evaluacion(
        entrada=entrada,
        pd=pd_valor,
        banda=calcular_banda(pd_valor, servicio.politica),
        grado=grado,
        decision=resultado.decision,
        ganancia_esperada=resultado.ganancia_esperada,
        cuota=cuota,
    )
