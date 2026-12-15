"""Explicación SHAP de una solicitud. SOLO para la vista interna del analista (CLAUDE.md, sección 8)."""
from dataclasses import dataclass
from typing import Any

from app.servicios.formulario import obtener_campos
from app.servicios.modelo import Modo, ServicioModelo

# Columnas del modelo que vienen del mismo dato; las demás se muestran con su propio nombre
CONCEPTO = {
    "inq_last_6mths_gt0": "inq_last_6mths",
    "mths_since_recent_inq_missing": "mths_since_recent_inq",
    "fico_mean": "fico",
    "sub_grade_num": "sub_grade",
}
PREFIJOS_CHAID = ("home_ownership", "purpose")
RELACIONES = ("installment_to_income", "revol_bal_to_income")
# No aparece en el formulario: el pipeline la calcula
NOMBRES_EXTRA = {"revol_bal_to_income": ("Saldo rotativo / ingreso anual", "Revolving balance to annual income")}


@dataclass(frozen=True)
class Contribucion:
    variable: str
    nombre_es: str
    nombre_en: str
    valor: float | str | None  # None: no se informó y el pipeline lo imputó
    contribucion: float


@dataclass(frozen=True)
class Explicacion:
    base: float
    contribuciones: list[Contribucion]


def _concepto(columna: str) -> str:
    for prefijo in PREFIJOS_CHAID:
        if columna.startswith(f"{prefijo}_CHAID"):
            return prefijo
    return CONCEPTO.get(columna, columna)


def _nombres() -> dict[str, tuple[str, str]]:
    nombres = dict(NOMBRES_EXTRA)
    for campo in obtener_campos():
        for variable in campo["variables"]:
            concepto = "fico" if variable.startswith("fico_range") else variable
            nombres[concepto] = (campo["nombre_es"], campo["nombre_en"])
    return nombres


def _valor(concepto: str, entrada: dict[str, Any], columnas: dict[str, float]) -> float | str | None:
    if concepto in RELACIONES:
        return columnas[concepto]
    if concepto == "fico":
        bajo, alto = entrada.get("fico_range_low"), entrada.get("fico_range_high")
        return None if bajo is None or alto is None else (bajo + alto) / 2
    return entrada.get(concepto)


def explicar(modo: Modo, entrada: dict[str, Any], servicio: ServicioModelo) -> Explicacion:
    """Contribuciones por concepto en logit calibrado: base + suma = logit(PD mostrada).

    La calibración de Platt es lineal sobre el logit, así que convertir es exacto y no recalibra nada.
    """
    pipeline = servicio.pipelines[modo]
    modelo = pipeline[-1]
    X = pipeline[:-1].transform(servicio.a_dataframe(modo, entrada))
    shap, base = modelo.contribuciones_shap(X)
    pendiente = float(modelo.calibrador.coef_[0, 0])
    intercepto = float(modelo.calibrador.intercept_[0])

    sumas: dict[str, float] = {}
    for columna, valor in shap.iloc[0].items():
        concepto = _concepto(columna)
        sumas[concepto] = sumas.get(concepto, 0.0) + pendiente * float(valor)

    nombres = _nombres()
    columnas = {c: float(X[c].iloc[0]) for c in RELACIONES}
    contribuciones = [
        Contribucion(concepto, *nombres[concepto], _valor(concepto, entrada, columnas), suma)
        for concepto, suma in sumas.items()
    ]
    contribuciones.sort(key=lambda c: abs(c.contribucion), reverse=True)
    return Explicacion(base=pendiente * float(base[0]) + intercepto, contribuciones=contribuciones)
