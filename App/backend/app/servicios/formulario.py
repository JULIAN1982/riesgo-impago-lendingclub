"""Metadatos del formulario, leídos de los dos CSV de App/docs/ (CLAUDE.md, sección 9)."""
import csv
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.servicios.modelo import ServicioModelo

DIR_DOCS = Path(__file__).resolve().parents[3] / "docs"
MODOS = {
    "Ambos": ["cliente_lc", "solicitud_nueva"],
    "Solo cliente LendingClub": ["cliente_lc"],
}
# La API no puede evaluar sin monto ni tasa; los demás obligatorios los marca el CSV
OBLIGATORIOS_API = {"loan_amnt", "int_rate"}
NUMERO = r"\d[\d.]*(?:,\d+)?"


def _leer_csv(nombre: str) -> list[dict[str, str]]:
    with (DIR_DOCS / nombre).open(encoding="utf-8-sig", newline="") as archivo:
        return list(csv.DictReader(archivo))


def _numero_es(texto: str) -> float:
    """Número con formato español: 17.464 -> 17464 y 34,51 -> 34.51."""
    return float(texto.replace(".", "").replace(",", "."))


def _rango(texto: str) -> tuple[float | None, float | None]:
    if m := re.fullmatch(rf"({NUMERO}) – ({NUMERO})", texto):
        return _numero_es(m[1]), _numero_es(m[2])
    if m := re.fullmatch(rf"Hasta ({NUMERO})", texto):
        return None, _numero_es(m[1])
    if m := re.fullmatch(rf"({NUMERO}) o más", texto):
        return _numero_es(m[1]), None
    return None, None


def _por_defecto(texto: str) -> float | str | None:
    if texto in ("—", "Obligatorio", ""):
        return None
    try:
        return float(texto)  # esta columna usa punto decimal
    except ValueError:
        return texto


@lru_cache(maxsize=1)
def obtener_opciones() -> dict[str, list[dict[str, str]]]:
    opciones: dict[str, list[dict[str, str]]] = {}
    for fila in _leer_csv("opciones_categoricas.csv"):
        opciones.setdefault(fila["Variable"], []).append(
            {
                "valor": fila["Valor"],
                "nombre_es": fila["En pantalla (español)"],
                "nombre_en": fila["En pantalla (inglés)"],
            }
        )
    return opciones


def nombre_de_opcion(variable: str, valor: str | None) -> str | None:
    """Nombre en español: purpose, "car" -> "Vehículo"."""
    return next((o["nombre_es"] for o in obtener_opciones()[variable] if o["valor"] == valor), None)


@lru_cache(maxsize=1)
def obtener_campos() -> list[dict[str, Any]]:
    campos = []
    for fila in _leer_csv("variables_formulario.csv"):
        minimo, maximo = _rango(fila["Rango (P1–P99)"])
        variable = fila["Variable"]
        campos.append(
            {
                "seccion": fila["Sección"],
                "nombre_es": fila["Campo en pantalla (español)"],
                "nombre_en": fila["Campo en pantalla (inglés)"],
                # "fico_range_low / fico_range_high" son dos; "—" y "(sin variable propia)", ninguna
                "variables": variable.split(" / ") if re.match("[a-z]", variable) else [],
                "origen": fila["Origen"],
                "control": fila["Control sugerido"],
                "rango_texto": fila["Rango (P1–P99)"],
                "rango_min": minimo,
                "rango_max": maximo,
                "por_defecto": _por_defecto(fila["Por defecto"]),
                "obligatorio": fila["Por defecto"] == "Obligatorio" or variable in OBLIGATORIOS_API,
                "modos": MODOS[fila["Modo"]],
                "notas": fila["Notas"] or None,
            }
        )
    return campos


def casos_de_ejemplo(servicio: ServicioModelo) -> list[dict[str, Any]]:
    """Solo las entradas (nunca el resultado esperado), con la forma que recibe POST /evaluar."""
    casos = []
    for n, caso in enumerate(servicio.casos_control, start=1):
        datos = dict(caso["entrada"])
        datos.pop("installment")  # la cuota se calcula con el monto y la tasa
        casos.append(
            {
                "id": caso["id"],
                "cliente": {  # ficticio: los casos de control no traen datos personales
                    "identificacion": f"PRUEBA{n:02}",
                    "nombre": f"Cliente de prueba {n:02}",
                    "autorizacion_datos": True,
                },
                "monto": datos.pop("loan_amnt"),
                "tasa": datos.pop("int_rate"),
                "datos": datos,
            }
        )
    return casos
