"""Modo demostración: se elige el rol sin clave. Las demás pruebas corren con MODO_DEMO=false."""
import re

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.seguridad import MAX_INTENTOS
from tests.test_acceso import ABIERTAS

con_demo = pytest.mark.parametrize("modo_demo", [True], indirect=True)


@con_demo
@pytest.mark.parametrize("rol", ["asesor", "analista"])
def test_se_entra_eligiendo_el_rol(anonimo, monkeypatch, rol):
    monkeypatch.delenv("CLAVE_ASESOR")  # no hacen falta
    monkeypatch.delenv("CLAVE_ANALISTA")
    assert anonimo.get("/api/sesion").json() == {"rol": None, "expira": None, "demo": True}
    r = anonimo.post("/api/sesion", json={"rol": rol})
    assert (r.status_code, r.json()["rol"], r.json()["demo"]) == (200, rol, True)
    assert "httponly" in r.headers["set-cookie"].lower()
    assert anonimo.get("/api/formulario").status_code == 200
    assert anonimo.get("/api/analista/solicitudes/1/explicacion").status_code == (404 if rol == "analista" else 403)

    assert anonimo.delete("/api/sesion").status_code == 204  # Salir, para cambiar de rol
    assert anonimo.get("/api/formulario").status_code == 401


@con_demo
def test_sin_elegir_rol_las_rutas_siguen_cerradas(anonimo):
    """Así entra el rol Cliente: sin sesión en el servidor, solo con lo que es público."""
    rutas = {(metodo.upper(), ruta) for ruta, metodos in app.openapi()["paths"].items() for metodo in metodos}
    for metodo, ruta in rutas - ABIERTAS:
        r = anonimo.request(metodo, re.sub(r"\{\w+\}", "1", ruta), json=None if metodo == "GET" else {})
        assert r.status_code == 401, f"{metodo} {ruta}"


@con_demo
def test_angel_pide_numero_e_identificacion_y_se_bloquea(anonimo, cliente, casos, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "clave-de-prueba")
    s = cliente.post("/api/evaluar", json={"modo": "cliente_lc", **casos["CTRL-01"]}).json()

    def abrir(identificacion):
        acceso = {"solicitud_id": s["id"], "identificacion": identificacion}
        return anonimo.post("/api/agente/solicitud", json=acceso).status_code

    assert abrir(s["cliente_identificacion"]) == 200
    assert [abrir(None), *(abrir("OTRA1") for _ in range(MAX_INTENTOS - 1))] == [404] * MAX_INTENTOS
    assert abrir(s["cliente_identificacion"]) == 429


@con_demo
def test_en_demo_no_se_usan_claves(anonimo, claves):
    assert anonimo.post("/api/sesion", json={"clave": claves["asesor"]}).status_code == 409


def test_sin_demo_no_se_entra_eligiendo_el_rol(anonimo):
    r = anonimo.post("/api/sesion", json={"rol": "analista"})
    assert r.status_code == 403
    assert "set-cookie" not in r.headers


@pytest.mark.parametrize("valor", [None, "", "1", "si", "verdadero", "false"])
def test_solo_true_lo_enciende(anonimo, monkeypatch, valor):
    """Si falta o está mal escrito, se piden las claves."""
    monkeypatch.delenv("MODO_DEMO") if valor is None else monkeypatch.setenv("MODO_DEMO", valor)
    assert anonimo.get("/api/sesion").json()["demo"] is False
    assert anonimo.post("/api/sesion", json={"rol": "asesor"}).status_code == 403


@pytest.mark.parametrize("modo_demo", [True, False], indirect=True)
def test_cambiar_de_modo_cierra_las_sesiones(cliente, modo_demo, monkeypatch):
    assert cliente.get("/api/formulario").status_code == 200
    monkeypatch.setenv("MODO_DEMO", "false" if modo_demo else "true")
    assert cliente.get("/api/formulario").status_code == 401


@pytest.mark.parametrize("datos", [{}, {"rol": "cliente"}, {"rol": "asesor", "clave": "x"}])
@con_demo
def test_peticiones_invalidas(anonimo, datos):
    assert TestClient(app).post("/api/sesion", json=datos).status_code == 422
