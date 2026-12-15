"""Documento del crédito en PDF y Excel."""
import re
from io import BytesIO

import pytest
from openpyxl import load_workbook
from pypdf import PdfReader
from sqlalchemy.orm import Session

from app.servicios.documentos.contenido import MARCA_SIMULACION, NOTA
from app.servicios.requisitos import MENSAJES
from app.tablas import Solicitud

APROBAR, REVISAR, RECHAZAR = "CTRL-01", "CTRL-19", "CTRL-17"


@pytest.fixture
def crear(cliente, casos):
    def _crear(caso, **datos_cliente):
        cuerpo = {"modo": "cliente_lc", **casos[caso]}
        cuerpo["cliente"] = {**cuerpo["cliente"], **datos_cliente}
        return cliente.post("/api/evaluar", json=cuerpo).json()

    return _crear


@pytest.fixture
def bajar(cliente):
    def _bajar(solicitud, extension):
        r = cliente.get(f"/api/solicitudes/{solicitud['id']}/documento.{extension}")
        assert r.status_code == 200
        assert f"plan_de_pagos_solicitud_{solicitud['id']}.{extension}" in r.headers["content-disposition"]
        return r.content

    return _bajar


def leer_pdf(contenido) -> list[str]:
    return [p.extract_text() for p in PdfReader(BytesIO(contenido)).pages]


def leer_excel(contenido):
    libro = load_workbook(BytesIO(contenido))
    assert libro.sheetnames == ["Resumen", "Plan de pagos"]
    return libro["Resumen"], libro["Plan de pagos"]


def ficha(hoja) -> dict:
    return {f[0].value: f[1] for f in hoja.iter_rows(max_col=2) if f[0].value is not None}


def es(valor: float) -> str:
    return "$" + f"{valor:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


@pytest.mark.parametrize("caso", [APROBAR, REVISAR, RECHAZAR])
def test_totales_y_cuotas_son_los_del_plan(cliente, crear, bajar, caso):
    s = crear(caso)
    plan = cliente.get("/api/plan-pagos", params={"monto": s["monto"], "tasa": s["tasa"]}).json()

    texto = "\n".join(leer_pdf(bajar(s, "pdf")))
    for valor in (plan["cuota"], plan["total_intereses"], plan["total_pagado"], s["monto"]):
        assert es(valor) in texto
    for f in plan["cuotas"]:
        fila = [str(f["numero"])] + [es(f[c]) for c in ("pago", "interes", "abono_capital", "saldo")]
        assert re.search(r"\s+".join(map(re.escape, fila)), texto), fila

    resumen, hoja_plan = leer_excel(bajar(s, "xlsx"))
    datos = ficha(resumen)
    assert datos["Cuota mensual"].value == plan["cuota"]
    assert datos["Total de intereses"].value == plan["total_intereses"]
    assert datos["Total a pagar"].value == plan["total_pagado"]
    assert datos["Número de cuotas"].value == 36
    *filas, total = hoja_plan.iter_rows(min_row=2, values_only=True)
    assert filas == [tuple(f[c] for c in ("numero", "pago", "interes", "abono_capital", "saldo")) for f in plan["cuotas"]]
    assert total == ("Total", "=SUM(B2:B37)", "=SUM(C2:C37)", "=SUM(D2:D37)", None)
    # Lo que suman esas fórmulas es el total del plan
    sumas = [round(sum(f[i] for f in filas), 2) for i in (1, 2, 3)]
    assert sumas == [plan["total_pagado"], plan["total_intereses"], s["monto"]]


def test_contenido_y_formato(cliente, crear, bajar):
    s = crear(REVISAR, nombre="Ana María Ñáñez", identificacion="CC1020304")
    texto = " ".join("\n".join(leer_pdf(bajar(s, "pdf"))).split())  # sin saltos de línea
    for esperado in (
        "Plan de pagos", f"Solicitud n.º {s['id']}", "Ana María Ñáñez", "CC1020304", "Consolidación de deudas",
        "19,99 %", "36 meses", "En revisión manual", "Verificación de identidad", "Revisión del analista", NOTA,
    ):
        assert esperado in texto

    resumen, hoja_plan = leer_excel(bajar(s, "xlsx"))
    datos = ficha(resumen)
    assert datos["Nombre"].value == "Ana María Ñáñez"
    assert datos["Identificación"].value == "CC1020304"
    assert datos["Propósito"].value == "Consolidación de deudas"
    assert datos["Estado"].value == "En revisión manual"
    assert datos["Revisión del analista"].value == "En espera"
    assert NOTA in datos
    # Números de verdad, con formato de moneda o de porcentaje
    assert datos["Monto"].value == s["monto"]
    assert datos["Tasa de interés anual"].value == pytest.approx(s["tasa"] / 100)
    assert datos["Tasa de interés anual"].number_format.endswith("%")
    celdas = [datos[c] for c in ("Monto", "Cuota mensual", "Total de intereses", "Total a pagar")]
    celdas += [c for fila in hoja_plan.iter_rows(min_row=2, max_row=37, min_col=2) for c in fila]
    assert all(c.data_type == "n" and c.number_format == "[$$-240A]#,##0.00" for c in celdas)
    assert all(c.data_type == "f" and c.number_format == "[$$-240A]#,##0.00" for c in hoja_plan[38][1:4])


@pytest.mark.parametrize("caso, decision", [(APROBAR, "Aprobar"), (REVISAR, "Revisar"), (RECHAZAR, "Rechazar")])
def test_mensaje_de_la_decision_antes_de_los_requisitos(crear, bajar, caso, decision):
    s = crear(caso)
    assert s["decision"] == decision and s["mensaje"] == MENSAJES[decision]
    resumen, _ = leer_excel(bajar(s, "xlsx"))
    excel = "\n".join(str(f[0]) for f in resumen.iter_rows(values_only=True) if f[0] is not None)
    for texto in (" ".join("\n".join(leer_pdf(bajar(s, "pdf"))).split()), excel):
        assert "No hay requisitos pendientes." not in texto
        posiciones = [texto.index(x) for x in (s["mensaje"], *(r["nombre"] for r in s["requisitos"]))]
        assert posiciones == sorted(posiciones)


def test_solo_lista_requisitos_pendientes(cliente, crear, bajar):
    s = crear(APROBAR)
    for r in s["requisitos"]:
        cliente.patch(f"/api/solicitudes/{s['id']}/requisitos/{r['id']}", json={"estado": "completo"})
    texto = "\n".join(leer_pdf(bajar(s, "pdf")))
    assert "Aprobada" in texto and "No hay requisitos pendientes." in texto
    assert "Firma del contrato" not in texto and MENSAJES["Aprobar"] not in texto


@pytest.mark.parametrize("caso", [APROBAR, REVISAR, RECHAZAR])
def test_no_incluye_pd_banda_ni_ganancia(crear, bajar, caso):
    s = crear(caso)
    resumen, hoja_plan = leer_excel(bajar(s, "xlsx"))
    celdas = [c for hoja in (resumen, hoja_plan) for fila in hoja.iter_rows() for c in fila if c.value is not None]
    pdf = bajar(s, "pdf")
    textos = [*leer_pdf(pdf), str(PdfReader(BytesIO(pdf)).metadata), *(str(c.value) for c in celdas)]
    for texto in textos:
        assert not re.search(r"\bPD\b|banda|ganancia|impago|probabilidad|riesgo|grado", texto, re.IGNORECASE)
        for secreto in (s["pd"], abs(s["ganancia_esperada"])):
            assert f"{secreto * 100:.1f}".replace(".", ",") + " %" not in texto
    numeros = [c.value for c in celdas if c.data_type == "n"]
    for secreto in (s["pd"], s["ganancia_esperada"]):
        assert all(abs(n - secreto) > 1e-6 and abs(n - secreto * 100) > 1e-6 for n in numeros)


def test_rechazo_lleva_la_marca_de_simulacion(crear, bajar):
    s = crear(RECHAZAR)
    paginas = leer_pdf(bajar(s, "pdf"))
    assert all(MARCA_SIMULACION in p for p in paginas)
    assert leer_excel(bajar(s, "xlsx"))[0]["A1"].value == MARCA_SIMULACION


@pytest.mark.parametrize("caso", [APROBAR, REVISAR])
def test_sin_rechazo_no_hay_marca(crear, bajar, caso):
    s = crear(caso)
    assert MARCA_SIMULACION not in "\n".join(leer_pdf(bajar(s, "pdf")))
    assert MARCA_SIMULACION not in ficha(leer_excel(bajar(s, "xlsx"))[0])


def test_nombre_con_caracteres_especiales(crear, bajar):
    """Ni etiquetas en el PDF ni fórmulas en Excel."""
    nombre = "=1+1 <b>Ruiz</b> & Cía"
    s = crear(APROBAR, nombre=nombre)
    assert nombre in "\n".join(leer_pdf(bajar(s, "pdf")))
    celda = ficha(leer_excel(bajar(s, "xlsx"))[0])["Nombre"]
    assert (celda.value, celda.data_type) == (nombre, "s")


def test_solicitud_anterior_sin_datos_del_cliente(cliente, crear, bajar, motor):
    s = crear(APROBAR)
    with Session(motor) as sesion:
        fila = sesion.get(Solicitud, s["id"])
        fila.cliente_nombre = fila.cliente_identificacion = fila.autorizacion_datos = fila.fecha_autorizacion = None
        sesion.commit()
    assert cliente.get(f"/api/solicitudes/{s['id']}").json()["cliente_nombre"] is None
    assert "No registrado" in "\n".join(leer_pdf(bajar(s, "pdf")))
    assert ficha(leer_excel(bajar(s, "xlsx"))[0])["Nombre"].value == "No registrado"


@pytest.mark.parametrize("extension", ["pdf", "xlsx"])
def test_solicitud_inexistente(cliente, extension):
    assert cliente.get(f"/api/solicitudes/999/documento.{extension}").status_code == 404
