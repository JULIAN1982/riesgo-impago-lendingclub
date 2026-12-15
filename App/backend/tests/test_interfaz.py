"""La interfaz compilada la entrega el mismo servicio que la API."""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.interfaz import montar_interfaz


@pytest.fixture
def web(tmp_path):
    (tmp_path / "dist" / "assets").mkdir(parents=True)
    (tmp_path / "dist" / "index.html").write_text("<div id=root>", encoding="utf-8")
    (tmp_path / "dist" / "assets" / "app-1.js").write_text("1", encoding="utf-8")
    (tmp_path / "secreto.txt").write_text("no", encoding="utf-8")
    app = FastAPI()
    app.get("/api/salud")(lambda: {"estado": "ok"})
    montar_interfaz(app, tmp_path / "dist")
    return TestClient(app)


@pytest.mark.parametrize("ruta", ["/", "/historial", "/analista/solicitudes/12", "/agente"])
def test_las_paginas_abren_directamente(web, ruta):
    r = web.get(ruta)
    assert (r.status_code, r.text, r.headers["cache-control"]) == (200, "<div id=root>", "no-cache")


def test_archivos(web):
    assert "immutable" in web.get("/assets/app-1.js").headers["cache-control"]
    assert web.get("/assets/vieja.js").status_code == 404  # nunca la página en lugar de un archivo
    for ruta in ("/%2e%2e/secreto.txt", "/..%5csecreto.txt", "/assets/%2e%2e/%2e%2e/secreto.txt"):
        assert web.get(ruta).status_code == 404


def test_la_api_no_se_confunde_con_una_pagina(web):
    assert web.get("/api/salud").json() == {"estado": "ok"}
    assert web.get("/api/no-existe").json() == {"detail": "Not Found"}
    assert web.post("/api/no-existe").status_code == 404


def test_sin_interfaz_compilada_la_api_funciona(tmp_path):
    app = FastAPI()
    montar_interfaz(app, tmp_path)
    assert TestClient(app).get("/").status_code == 404
