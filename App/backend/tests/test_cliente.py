"""Datos del cliente y autorización de tratamiento de datos."""
from datetime import datetime, timedelta, timezone

import pytest

CLIENTE = {"identificacion": "CC1020304", "nombre": "Ana María Ñáñez", "autorizacion_datos": True}


def evaluar(cliente_http, caso, **cambios):
    return cliente_http.post(
        "/api/evaluar", json={"modo": "cliente_lc", **caso, "cliente": {**CLIENTE, **cambios}}
    )


def test_se_guardan_y_se_muestran_completos(cliente, casos):
    r = evaluar(cliente, casos["CTRL-01"])
    assert r.status_code == 200
    id_ = r.json()["id"]
    for cuerpo in (r.json(), cliente.get(f"/api/solicitudes/{id_}").json(), cliente.post("/api/solicitudes/buscar", json={}).json()["elementos"][0]):
        assert cuerpo["cliente_identificacion"] == "CC1020304"
        assert cuerpo["cliente_nombre"] == "Ana María Ñáñez"
        assert cuerpo["autorizacion_datos"] is True
        hace = datetime.now(timezone.utc) - datetime.fromisoformat(cuerpo["fecha_autorizacion"])
        assert timedelta(0) <= hace < timedelta(minutes=1)


def test_no_entran_al_modelo(cliente, casos):
    a = evaluar(cliente, casos["CTRL-01"]).json()
    b = evaluar(cliente, casos["CTRL-01"], identificacion="ZZZ99999", nombre="Otra Persona").json()
    assert a["pd"] == b["pd"]
    entrada = cliente.get(f"/api/solicitudes/{a['id']}").json()["entrada"]
    assert "Ana" not in str(entrada) and "CC1020304" not in str(entrada)


@pytest.mark.parametrize("identificacion", ["12345", "A" * 20])
def test_identificacion_valida(cliente, casos, identificacion):
    assert evaluar(cliente, casos["CTRL-01"], identificacion=identificacion).status_code == 200


def test_nombre_sin_espacios_sobrantes(cliente, casos):
    assert evaluar(cliente, casos["CTRL-01"], nombre="  Ana   Ruiz ").json()["cliente_nombre"] == "Ana Ruiz"


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("identificacion", ""), ("identificacion", "1234"), ("identificacion", "1" * 21),
        ("identificacion", "123 456"), ("identificacion", "12.345.678"), ("identificacion", "12345\n"),
        ("nombre", ""), ("nombre", "Al"), ("nombre", "    "), ("nombre", "a" * 101), ("nombre", "Ana\x00Ruiz"),
        ("autorizacion_datos", False), ("autorizacion_datos", None), ("autorizacion_datos", "true"),
    ],
)
def test_datos_invalidos(cliente, casos, campo, valor):
    r = evaluar(cliente, casos["CTRL-01"], **{campo: valor})
    assert r.status_code == 422
    assert r.json()["detail"][0]["campo"] == f"cliente.{campo}"
    assert r.json()["detail"][0]["mensaje"] != "Valor no válido"
    assert cliente.post("/api/solicitudes/buscar", json={}).json()["total"] == 0


def test_sin_datos_del_cliente_no_se_calcula(cliente, casos):
    caso = {k: v for k, v in casos["CTRL-01"].items() if k != "cliente"}
    r = cliente.post("/api/evaluar", json={"modo": "cliente_lc", **caso})
    assert (r.status_code, r.json()["detail"]) == (422, [{"campo": "cliente", "mensaje": "Este campo es obligatorio"}])
