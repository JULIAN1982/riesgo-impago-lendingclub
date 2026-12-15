"""Carga de los artefactos exportados desde el notebook y cálculo de la PD.

La carpeta modelo/ es de solo lectura: aquí solo se lee.
"""
import json
import sys
from dataclasses import dataclass
from enum import Enum
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import pandas as pd

DIR_MODELO = Path(__file__).resolve().parents[2] / "modelo"
PLAZO_MESES = 36  # el modelo solo aplica a préstamos a 36 meses


class Modo(str, Enum):
    CLIENTE_LC = "cliente_lc"
    SOLICITUD_NUEVA = "solicitud_nueva"


ARCHIVOS_PIPELINE = {
    Modo.CLIENTE_LC: "pipeline_pd_con_subgrado.joblib",
    Modo.SOLICITUD_NUEVA: "pipeline_pd_sin_subgrado.joblib",
}


def _importar_preprocesamiento():
    """Importa preprocesamiento_pd con su nombre exacto (joblib lo necesita para deserializar)."""
    if str(DIR_MODELO) not in sys.path:
        sys.path.insert(0, str(DIR_MODELO))
    # Evita que Python escriba __pycache__ dentro de modelo/
    valor_previo = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        import preprocesamiento_pd
    finally:
        sys.dont_write_bytecode = valor_previo
    return preprocesamiento_pd


def calcular_cuota(monto: float, tasa: float, plazo: int = PLAZO_MESES) -> float:
    """Cuota fija mensual, con la misma función que usa el pipeline."""
    return float(_importar_preprocesamiento().calcular_cuota(monto, tasa, plazo))


def _leer_json(nombre: str) -> Any:
    return json.loads((DIR_MODELO / nombre).read_text(encoding="utf-8"))


@dataclass(frozen=True)
class ServicioModelo:
    pipelines: dict[Modo, Any]
    entradas: list[str]
    manifiesto: dict[str, Any]
    politica: dict[str, Any]
    tasa_a_grado: dict[str, Any]
    casos_control: list[dict[str, Any]]

    def version(self, modo: Modo) -> str:
        """Nombre y fecha del manifiesto, p. ej. "xgboost+platt · 2026-12-15"."""
        datos = next(m for m in self.manifiesto["modos"].values() if m["archivo"] == ARCHIVOS_PIPELINE[modo])
        fecha = self.manifiesto["fecha"].split()[0]
        return f"{datos['modelo']}+{datos['calibracion']} · {fecha}"

    def pd_media_prueba(self, modo: Modo) -> float:
        """PD media del modelo en el conjunto de prueba (0-1), desde el manifiesto."""
        nombre = next(n for n, m in self.manifiesto["modos"].items() if m["archivo"] == ARCHIVOS_PIPELINE[modo])
        fila = next(f for f in self.manifiesto["verificacion_prueba"] if f["pipeline"] == nombre)
        return fila["pd_media_app_%"] / 100

    def a_dataframe(self, modo: Modo, datos: dict[str, Any]) -> pd.DataFrame:
        """Solicitud cruda como DataFrame de una fila, con todas las entradas del pipeline."""
        fila = {campo: datos.get(campo) for campo in self.entradas}
        if modo is Modo.SOLICITUD_NUEVA:
            fila["sub_grade"] = None  # este modo no usa el subgrado
        return pd.DataFrame([fila], columns=self.entradas)

    def calcular_pd(self, modo: Modo, datos: dict[str, Any]) -> float:
        """PD calibrada (0-1) de una solicitud con los campos crudos."""
        return float(self.pipelines[modo].predict_proba(self.a_dataframe(modo, datos))[0, 1])


@lru_cache(maxsize=1)
def obtener_servicio_modelo() -> ServicioModelo:
    """Carga los artefactos una sola vez por proceso."""
    ppd = _importar_preprocesamiento()
    return ServicioModelo(
        pipelines={modo: joblib.load(DIR_MODELO / archivo) for modo, archivo in ARCHIVOS_PIPELINE.items()},
        entradas=list(ppd.ENTRADAS),
        manifiesto=_leer_json("manifiesto_modelo.json"),
        politica=_leer_json("parametros_politica.json"),
        tasa_a_grado=_leer_json("tasa_a_grado.json"),
        casos_control=_leer_json("casos_control.json"),
    )
