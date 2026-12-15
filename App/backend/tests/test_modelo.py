"""«Acerca del modelo»: cifras de la evaluación, sin pesos por variable ni economía por grado."""
import json
from pathlib import Path

import pytest
from openpyxl import load_workbook

from app.servicios.evaluacion_prueba import ARCHIVO, obtener_evaluacion_prueba

REPORTS = Path(__file__).resolve().parents[3] / "Reports"
METRICAS = {
    "AUC": "auc", "Gini": "gini", "KS": "ks", "Brier": "brier", "ECE": "ece",
    "PD media": "pd_media", "Impago real": "impago_real",
}


def copia_de_reports() -> dict:
    """Lo que debe tener el archivo de la app. Para actualizarlo: python -m tests.test_modelo"""
    prueba = json.loads((REPORTS / "Evaluacion Prueba/resultados_prueba.json").read_text(encoding="utf-8"))
    registro = json.loads((REPORTS / "Evaluacion Prueba/registro_prueba.json").read_text(encoding="utf-8"))
    bandas = load_workbook(REPORTS / "Evaluacion Prueba/Resultados prueba.xlsx", data_only=True)["Bandas"]
    conjuntos = load_workbook(REPORTS / "Impago/Partición temporal.xlsx", data_only=True).worksheets[0]

    def mejora(escenario: str) -> dict:
        datos = prueba["politica_prueba"][f"Política: revisiones {escenario}"]
        return {
            "valor": datos["Mejora vs aprobar todo (%)"] / 100,
            "ic95": [datos[f"IC 95 % mejora {extremo}"] / 100 for extremo in ("inferior", "superior")],
        }

    return {
        "fuente": "Reports/Evaluacion Prueba y Reports/Impago (notebook)",
        "fecha": registro["fecha"],
        "repeticiones_bootstrap": registro["n_bootstrap"],
        "conjuntos": [
            {"nombre": nombre, "desde": desde, "hasta": hasta, "prestamos": prestamos}
            for nombre, desde, hasta, prestamos, *_ in conjuntos.iter_rows(min_row=2, values_only=True)
        ],
        "metricas": {clave: prueba["metricas_prueba"][n] for n, clave in METRICAS.items()},
        "ic95": {clave: prueba["ic95"][n] for n, clave in METRICAS.items()},
        "bandas": [
            {"nombre": nombre, "prestamos": prestamos, "pd_media": pd_media, "impago_real": impago}
            for nombre, prestamos, pd_media, impago, *_ in bandas.iter_rows(min_row=2, values_only=True)
        ],
        "decisiones": {d: v / 100 for d, v in prueba["distribucion_decisiones"].items()},
        "mejora_revisiones_aprobadas": mejora("aprobadas"),
        "mejora_revisiones_rechazadas": mejora("rechazadas"),
    }


@pytest.mark.skipif(not REPORTS.exists(), reason="Reports/ solo existe en el computador del proyecto")
def test_las_cifras_son_las_de_reports():
    assert obtener_evaluacion_prueba() == copia_de_reports()


def test_modelo(anonimo, servicio):
    r = anonimo.get("/api/modelo")  # sin sesión: la página es pública
    assert r.status_code == 200
    cuerpo = r.json()

    con, sin = cuerpo["modelos"]
    assert (con["modo"], con["conjunto"]) == ("cliente_lc", "prueba")
    assert con["metricas"]["auc"] == pytest.approx(0.7042, abs=1e-4)
    assert con["metricas"]["ks"] == pytest.approx(0.2953, abs=1e-4)
    assert con["metricas"]["ece"] == pytest.approx(0.0050, abs=1e-4)
    assert con["metricas"]["pd_media"] == pytest.approx(servicio.pd_media_prueba(con["modo"]), abs=1e-9)
    for nombre, (bajo, alto) in con["ic95"].items():
        assert bajo <= con["metricas"][nombre] <= alto

    # Este modelo solo se midió en validación
    assert (sin["modo"], sin["conjunto"], sin["ic95"]) == ("solicitud_nueva", "validacion", None)
    assert sin["metricas"]["auc"] == pytest.approx(0.6849, abs=1e-4)
    assert [m["version"] for m in cuerpo["modelos"]] == list(anonimo.get("/api/salud").json()["version_modelo"].values())

    assert [b["nombre"] for b in cuerpo["bandas"]] == list("ABCDE")
    assert sum(b["prestamos"] for b in cuerpo["bandas"]) == cuerpo["conjuntos"][2]["prestamos"] == 162236
    assert sum(cuerpo["decisiones"].values()) == pytest.approx(1, abs=1e-4)
    assert cuerpo["mejora_revisiones_aprobadas"]["valor"] == pytest.approx(0.1725, abs=1e-4)
    assert cuerpo["mejora_revisiones_rechazadas"]["valor"] == pytest.approx(0.1576, abs=1e-4)
    assert cuerpo["versiones"]["xgboost"] == "2.1.1"


def test_no_expone_pesos_ni_economia(anonimo, servicio):
    cuerpo = anonimo.get("/api/modelo").json()
    assert set(cuerpo) == {
        "fecha_evaluacion", "repeticiones_bootstrap", "conjuntos", "modelos", "bandas", "decisiones",
        "mejora_revisiones_aprobadas", "mejora_revisiones_rechazadas", "versiones",
    }
    texto = json.dumps(cuerpo).lower()
    for prohibido in ("shap", "contribucion", "importancia", "pd_limite", *servicio.entradas):
        assert prohibido not in texto


if __name__ == "__main__":
    ARCHIVO.write_text(json.dumps(copia_de_reports(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
