"""Protección de los datos personales: sesiones, bloqueo, rutas y registros."""
import logging
import re
from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.base_datos import obtener_motor
from app.main import app
from app.privacidad_http import SinParametros
from app.seguridad import MAX_INTENTOS
from app.tablas import IntentoFallido, SesionAcceso

# Las únicas rutas sin sesión. Agregar una aquí es una decisión: no debe mostrar datos de solicitudes.
ABIERTAS = {
    ("GET", "/api/salud"),
    ("GET", "/api/politica"),
    ("GET", "/api/modelo"),
    ("GET", "/api/sesion"),
    ("POST", "/api/sesion"),
    ("DELETE", "/api/sesion"),
    # ÁNGEL: pide número e identificación
    ("GET", "/api/agente"),
    ("POST", "/api/agente"),
    ("POST", "/api/agente/solicitud"),
}


def test_ninguna_ruta_queda_abierta_por_error(anonimo):
    """Recorre todas las rutas que publica la aplicación: una nueva sin proteger hace fallar esta prueba."""
    rutas = {(metodo.upper(), ruta) for ruta, metodos in app.openapi()["paths"].items() for metodo in metodos}
    assert ABIERTAS < rutas
    for metodo, ruta in rutas - ABIERTAS:
        r = anonimo.request(metodo, re.sub(r"\{\w+\}", "1", ruta), json=None if metodo == "GET" else {})
        assert r.status_code == 401, f"{metodo} {ruta} respondió {r.status_code} sin sesión"
        assert r.json() == {"detail": "Inicia sesión para continuar."}


def test_el_asesor_no_entra_a_ninguna_ruta_del_analista(cliente):
    rutas = [(m, r) for r, metodos in app.openapi()["paths"].items() for m in metodos if r.startswith("/api/analista")]
    assert rutas
    for metodo, ruta in rutas:
        assert cliente.request(metodo, re.sub(r"\{\w+\}", "1", ruta)).status_code == 403


def test_ninguna_ruta_se_oculta_del_contrato():
    """La prueba anterior recorre el contrato: una ruta con include_in_schema=False se le escaparía."""
    archivos = list((Path(__file__).resolve().parents[1] / "app").rglob("*.py"))
    assert archivos
    assert not [p.name for p in archivos if "include_in_schema" in p.read_text(encoding="utf-8")]


def test_cada_clave_abre_su_rol(anonimo, claves):
    assert anonimo.get("/api/sesion").json() == {"rol": None, "expira": None, "demo": False}
    for rol, clave in claves.items():
        assert anonimo.post("/api/sesion", json={"clave": clave}).json()["rol"] == rol
        assert anonimo.get("/api/sesion").json()["rol"] == rol
        assert anonimo.get("/api/formulario").status_code == 200


def test_la_cookie_no_la_lee_la_pagina(anonimo, claves):
    r = anonimo.post("/api/sesion", json={"clave": claves["asesor"]})
    cookie = r.headers["set-cookie"].lower()
    for atributo in ("httponly", "samesite=strict", "max-age=28800", "path=/api"):
        assert atributo in cookie
    assert "secure" not in cookie  # http en local
    assert anonimo.cookies["sesion"] not in r.text
    https = anonimo.post("/api/sesion", json={"clave": claves["asesor"]}, headers={"X-Forwarded-Proto": "https"})
    assert "secure" in https.headers["set-cookie"].lower()


def test_salir_cierra_la_sesion_en_el_servidor(cliente):
    token = cliente.cookies["sesion"]
    assert cliente.delete("/api/sesion").status_code == 204
    assert "sesion" not in cliente.cookies
    # Ni siquiera sirve una copia de la cookie
    assert cliente.get("/api/formulario", headers={"Cookie": f"sesion={token}"}).status_code == 401


def test_la_sesion_vence(cliente, motor):
    with Session(motor) as sesion:
        acceso = sesion.scalar(select(SesionAcceso))
        assert cliente.cookies["sesion"] not in acceso.huella
        acceso.expira -= timedelta(hours=8)
        sesion.commit()
    assert cliente.get("/api/formulario").status_code == 401
    assert cliente.get("/api/sesion").json()["rol"] is None


def test_cambiar_una_clave_cierra_sus_sesiones(cliente, analista, monkeypatch):
    monkeypatch.setenv("CLAVE_ASESOR", "otra-clave")
    assert cliente.get("/api/formulario").status_code == 401
    assert analista.get("/api/formulario").status_code == 200


def test_cookie_inventada(anonimo):
    assert anonimo.get("/api/formulario", headers={"Cookie": "sesion=inventada"}).status_code == 401


@pytest.mark.parametrize(
    ("asesor", "analista", "mensaje"), [("", "", "no está configurado"), ("igual", "igual", "deben ser distintas")]
)
def test_claves_mal_configuradas_no_dejan_entrar(anonimo, monkeypatch, asesor, analista, mensaje):
    monkeypatch.setenv("CLAVE_ASESOR", asesor)
    monkeypatch.setenv("CLAVE_ANALISTA", analista)
    r = anonimo.post("/api/sesion", json={"clave": asesor})
    assert r.status_code == 503
    assert mensaje in r.json()["detail"]
    assert anonimo.get("/api/politica").status_code == 200


def test_un_rol_sin_clave_no_entra(anonimo, claves, monkeypatch):
    monkeypatch.setenv("CLAVE_ANALISTA", "")
    assert anonimo.post("/api/sesion", json={"clave": ""}).status_code == 401
    assert anonimo.post("/api/sesion", json={"clave": claves["asesor"]}).status_code == 200


def vencer_bloqueo(motor):
    with Session(motor) as sesion:
        for intento in sesion.scalars(select(IntentoFallido)):
            intento.fecha -= timedelta(minutes=15)
        sesion.commit()


def test_bloqueo_por_claves_equivocadas(anonimo, claves, motor):
    def entrar(clave):
        return anonimo.post("/api/sesion", json={"clave": clave}).status_code

    assert [entrar("mala") for _ in range(MAX_INTENTOS - 1)] == [401] * 4
    assert entrar(claves["asesor"]) == 200  # un acierto no reinicia la cuenta
    assert entrar("mala") == 401
    assert entrar(claves["analista"]) == 429
    assert anonimo.get("/api/formulario").status_code == 200  # las sesiones abiertas siguen

    vencer_bloqueo(motor)
    assert entrar("mala") == 401
    with Session(motor) as sesion:
        assert len(sesion.scalars(select(IntentoFallido)).all()) == 1  # los vencidos se borran


def test_bloqueo_en_angel(anonimo, cliente, casos, claves, motor, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "clave-de-prueba")
    s = cliente.post("/api/evaluar", json={"modo": "cliente_lc", **casos["CTRL-01"]}).json()
    bueno = {"solicitud_id": s["id"], "identificacion": s["cliente_identificacion"]}
    malo = {**bueno, "identificacion": "OTRA1"}

    def abrir(acceso):
        return anonimo.post("/api/agente/solicitud", json=acceso).status_code

    def conversar(acceso):
        return anonimo.post("/api/agente", json={"mensaje": "Hola", "solicitud": acceso}).status_code

    # Las dos formas de llegar a una solicitud suman a la misma cuenta
    assert [abrir(malo), abrir(malo), abrir(malo), conversar(malo), conversar(malo)] == [404] * 5
    assert abrir(bueno) == conversar(bueno) == 429
    assert anonimo.post("/api/sesion", json={"clave": claves["asesor"]}).status_code == 200  # cuentas separadas
    vencer_bloqueo(motor)
    assert abrir(bueno) == 200


def test_el_bloqueo_usa_la_direccion_real_detras_del_proxy(anonimo, claves, monkeypatch, motor):
    """En Render todas las peticiones llegan desde el proxy: el bloqueo de una persona no debe afectar a las demás."""
    monkeypatch.setenv("ENCABEZADO_IP", "CF-Connecting-IP")

    def entrar(clave, ip, **otros):
        encabezados = {"CF-Connecting-IP": ip, **otros}
        return anonimo.post("/api/sesion", json={"clave": clave}, headers=encabezados).status_code

    # Inventar X-Forwarded-For en cada intento no evita el bloqueo
    intentos = [entrar("mala", "203.0.113.7", **{"X-Forwarded-For": f"198.51.100.{n}"}) for n in range(6)]
    assert intentos == [401] * 5 + [429]
    assert entrar(claves["asesor"], "203.0.113.8") == 200
    assert entrar("mala", "no es una dirección".encode()) == 401  # se usa la de la conexión
    with Session(motor) as sesion:
        assert set(sesion.scalars(select(IntentoFallido.origen))) == {"203.0.113.7", "testclient"}


def test_sin_proxy_no_se_cree_en_el_encabezado(anonimo):
    for n in range(5):
        anonimo.post("/api/sesion", json={"clave": "mala"}, headers={"CF-Connecting-IP": f"203.0.113.{n}"})
    assert anonimo.post("/api/sesion", json={"clave": "mala"}).status_code == 429


@pytest.mark.parametrize("inicio", ["postgres://", "postgresql://", "postgresql+psycopg://"])
def test_la_direccion_de_neon_se_acepta_como_la_entrega(monkeypatch, inicio):
    monkeypatch.setenv("DATABASE_URL", f" {inicio}u:c@servidor.neon.tech/base?sslmode=require\n")
    obtener_motor.cache_clear()
    try:
        url = obtener_motor().url
    finally:
        obtener_motor.cache_clear()
    assert (url.drivername, url.host, url.query["sslmode"]) == ("postgresql+psycopg", "servidor.neon.tech", "require")


def test_los_registros_no_guardan_parametros(anonimo):
    registro = logging.LogRecord(
        "uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d',
        ("127.0.0.1:1", "GET", "/api/solicitudes?busqueda=Ana%20Ruiz", "1.1", 200), None,
    )
    assert SinParametros().filter(registro)
    assert registro.getMessage() == '127.0.0.1:1 - "GET /api/solicitudes HTTP/1.1" 200'
    # Y la app lo activa al arrancar
    assert any(isinstance(f, SinParametros) for f in logging.getLogger("uvicorn.access").filters)


def test_la_busqueda_no_se_acepta_en_la_direccion(cliente):
    assert cliente.get("/api/solicitudes", params={"busqueda": "ana"}).status_code in (404, 405)


def test_el_navegador_no_conserva_las_respuestas(cliente, casos):
    s = cliente.post("/api/evaluar", json={"modo": "cliente_lc", **casos["CTRL-01"]}).json()
    for ruta in (f"solicitudes/{s['id']}", f"solicitudes/{s['id']}/documento.pdf", "sesion"):
        assert cliente.get(f"/api/{ruta}").headers["cache-control"] == "no-store"
