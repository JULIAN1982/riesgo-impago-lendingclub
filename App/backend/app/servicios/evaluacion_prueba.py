"""Resultados de la evaluación en prueba, para «Acerca del modelo».

Son una copia de Reports/, que no se publica con la app. `tests/test_modelo.py` comprueba que sigan iguales.
"""
import json
from functools import lru_cache
from pathlib import Path
from typing import Any

ARCHIVO = Path(__file__).resolve().parents[1] / "datos" / "evaluacion_prueba.json"


@lru_cache(maxsize=1)
def obtener_evaluacion_prueba() -> dict[str, Any]:
    return json.loads(ARCHIVO.read_text(encoding="utf-8"))
