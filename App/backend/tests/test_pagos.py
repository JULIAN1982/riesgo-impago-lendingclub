from decimal import Decimal

import pytest

BASE = {"monto": 12000, "tasa": 11.5}


def test_plan_de_pagos(cliente):
    plan = cliente.get("/api/plan-pagos", params=BASE).json()

    assert (plan["cuota"], plan["total_intereses"], plan["total_pagado"]) == (395.71, 2245.63, 14245.63)
    assert len(plan["cuotas"]) == plan["plazo"] == 36
    assert (plan["cuotas"][0]["interes"], plan["cuotas"][0]["abono_capital"]) == (115.00, 280.71)
    assert plan["cuotas"][-1]["saldo"] == 0


def test_simular_abono(cliente):
    r = cliente.post("/api/simular-abono", json={**BASE, "abono": 1000, "cuota_numero": 12}).json()

    assert (r["cuota_final"], r["total_intereses"], r["intereses_ahorrados"]) == (33, 2001.50, 244.13)
    assert r["cuota"] == 395.71
    assert r["total_pagado"] == 14001.50
    assert len(r["cuotas"]) == 33
    assert r["cuotas"][11]["abono_extra"] == 1000
    assert r["cuotas"][-1]["saldo"] == 0


def _sumar(filas, campo):
    return sum(Decimal(str(f[campo])) for f in filas)


def _verificar_filas(respuesta, monto):
    """Cada fila cuadra al centavo y los totales son la suma exacta de las filas."""
    saldo = Decimal(str(monto))
    for f in respuesta["cuotas"]:
        pago, interes, capital = (Decimal(str(f[c])) for c in ("pago", "interes", "abono_capital"))
        saldo -= capital
        assert pago == interes + capital
        assert Decimal(str(f["saldo"])) == saldo
    assert saldo == 0
    assert _sumar(respuesta["cuotas"], "abono_capital") == Decimal(str(monto))
    assert _sumar(respuesta["cuotas"], "interes") == Decimal(str(respuesta["total_intereses"]))
    assert _sumar(respuesta["cuotas"], "pago") == Decimal(str(respuesta["total_pagado"]))


@pytest.mark.parametrize(("monto", "tasa"), [(12000, 11.5), (1000, 6.03), (9999.99, 13.37), (35000, 22.9)])
def test_filas_y_totales_cuadran_al_centavo(cliente, monto, tasa):
    plan = cliente.get("/api/plan-pagos", params={"monto": monto, "tasa": tasa}).json()
    _verificar_filas(plan, monto)
    assert len(plan["cuotas"]) == 36
    assert {f["pago"] for f in plan["cuotas"][:-1]} == {plan["cuota"]}  # solo cambia la última

    cuerpo = {"monto": monto, "tasa": tasa, "abono": 333.33, "cuota_numero": 7}
    _verificar_filas(cliente.post("/api/simular-abono", json=cuerpo).json(), monto)


def test_abono_mayor_que_el_saldo_cancela_el_credito(cliente):
    r = cliente.post("/api/simular-abono", json={**BASE, "abono": 50000, "cuota_numero": 1}).json()

    assert r["cuota_final"] == 1
    assert r["abono_aplicado"] == pytest.approx(12000 - 280.71, abs=0.01)
    assert r["total_pagado"] == 12115.00


def test_abono_en_la_ultima_cuota_no_cambia_nada(cliente):
    r = cliente.post("/api/simular-abono", json={**BASE, "abono": 1000, "cuota_numero": 36}).json()
    assert (r["cuota_final"], r["abono_aplicado"], r["intereses_ahorrados"]) == (36, 0, 0)


@pytest.mark.parametrize("cambio", [{"monto": 0}, {"monto": "nan"}, {"tasa": -1}, {"tasa": "abc"}, {"plazo": 60}])
def test_plan_rechaza_valores_invalidos(cliente, cambio):
    assert cliente.get("/api/plan-pagos", params={**BASE, **cambio}).status_code == 422


@pytest.mark.parametrize("cuota_numero", [0, 37])
def test_abono_rechaza_cuotas_inexistentes(cliente, cuota_numero):
    r = cliente.post("/api/simular-abono", json={**BASE, "abono": 100, "cuota_numero": cuota_numero})
    assert r.status_code == 422
