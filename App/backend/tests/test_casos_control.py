"""Los 20 casos de control exportados del notebook deben reproducirse en la app."""
import json

import pytest

from app.servicios.modelo import DIR_MODELO, Modo
from app.servicios.politica import aplicar_politica, calcular_banda, grado_desde_subgrado

# Windows y Linux difieren en los últimos decimales (máximo visto: 4e-8). La banda y la decisión se comparan exactas
TOLERANCIA = 1e-6
CASOS = json.loads((DIR_MODELO / "casos_control.json").read_text(encoding="utf-8"))

por_caso = pytest.mark.parametrize("caso", CASOS, ids=[c["id"] for c in CASOS])


def test_hay_20_casos():
    assert len(CASOS) == 20


@por_caso
def test_cliente_lc(servicio, caso):
    esperado = caso["esperado_con_subgrado"]
    pd_valor = servicio.calcular_pd(Modo.CLIENTE_LC, caso["entrada"])
    resultado = aplicar_politica(pd_valor, grado_desde_subgrado(caso["entrada"]["sub_grade"]), servicio.politica)

    assert pd_valor == pytest.approx(esperado["pd"], rel=0, abs=TOLERANCIA)
    assert calcular_banda(pd_valor, servicio.politica) == esperado["banda"]
    assert resultado.decision == esperado["decision"]
    assert resultado.grado == esperado["grado"]
    assert resultado.ganancia_esperada == pytest.approx(esperado["ganancia_esperada"], rel=0, abs=TOLERANCIA)


@por_caso
def test_solicitud_nueva(servicio, caso):
    esperado = caso["esperado_sin_subgrado"]
    pd_valor = servicio.calcular_pd(Modo.SOLICITUD_NUEVA, caso["entrada"])

    assert pd_valor == pytest.approx(esperado["pd"], rel=0, abs=TOLERANCIA)
    assert calcular_banda(pd_valor, servicio.politica) == esperado["banda"]
