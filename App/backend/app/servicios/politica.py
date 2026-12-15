"""Política de crédito (CLAUDE.md, sección 6).

Los parámetros vienen de modelo/parametros_politica.json y modelo/tasa_a_grado.json.
El grado sale del subgrado en cliente_lc y se deduce de la tasa en solicitud_nueva.
"""
from dataclasses import dataclass
from typing import Any

import numpy as np


@dataclass(frozen=True)
class ResultadoPolitica:
    grado: str
    ganancia_esperada: float
    decision: str


@dataclass(frozen=True)
class GradoDeducido:
    grado: str
    aviso: str | None  # solo si la tasa está fuera del rango observado


def grado_desde_subgrado(sub_grade: str) -> str:
    """Primera letra del subgrado (A1-A5 -> A)."""
    return sub_grade.strip().upper()[0]


def _porcentaje(valor: float) -> str:
    return f"{valor:.2f}".replace(".", ",") + " %"


def deducir_grado(tasa: float, regla: dict[str, Any]) -> GradoDeducido:
    """Grado según la tasa anual en porcentaje, con intervalos (a, b]."""
    grado = regla["grados"][int(np.searchsorted(regla["cortes_tasa_pct"], tasa, side="left"))]
    p1, p99 = regla["rango_observado_pct"]["p1"], regla["rango_observado_pct"]["p99"]
    aviso = None
    if not p1 <= tasa <= p99:
        aviso = (
            "La tasa ingresada está fuera del rango observado en los datos "
            f"({_porcentaje(p1)} – {_porcentaje(p99)}); el resultado es menos confiable."
        )
    return GradoDeducido(grado=grado, aviso=aviso)


def calcular_banda(pd_valor: float, politica: dict[str, Any]) -> str:
    """Banda A-E con intervalos (a, b]."""
    bandas = politica["bandas"]
    return bandas["nombres"][int(np.searchsorted(bandas["cortes_pd"], pd_valor, side="left"))]


def aplicar_politica(pd_valor: float, grado: str, politica: dict[str, Any]) -> ResultadoPolitica:
    """Ganancia esperada por peso prestado y decisión, según el grado."""
    economia = politica["economia_por_grado"][grado]
    margen = politica["margen_revision"]
    ganancia = (1 - pd_valor) * economia["G"] - pd_valor * economia["L"]
    if ganancia >= margen:
        decision = "Aprobar"
    elif ganancia <= -margen:
        decision = "Rechazar"
    else:
        decision = "Revisar"
    return ResultadoPolitica(grado=grado, ganancia_esperada=ganancia, decision=decision)
