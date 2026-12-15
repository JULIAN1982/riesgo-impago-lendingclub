from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.base_datos import obtener_sesion
from app.main import app
from app.servicios.modelo import obtener_servicio_modelo


@pytest.fixture(autouse=True)
def _sin_openrouter(monkeypatch):
    """Ninguna prueba usa la clave real: ÁNGEL se prueba con un Claude simulado."""
    for variable in ("OPENROUTER_API_KEY", "LLM_MODEL", "LLM_MAX_TOKENS", "LLM_TEMPERATURE"):
        monkeypatch.delenv(variable, raising=False)


CLAVES = {"asesor": "clave-asesor-de-prueba", "analista": "clave-analista-de-prueba"}


@pytest.fixture
def modo_demo(request):
    """Apagado, salvo en las pruebas que lo piden: parametrize("modo_demo", [...], indirect=True)."""
    return getattr(request, "param", False)


@pytest.fixture(autouse=True)
def claves(monkeypatch, modo_demo):
    monkeypatch.setenv("MODO_DEMO", "true" if modo_demo else "false")
    for variable in ("LIMPIEZA_DIARIA", "ENCABEZADO_IP"):  # solo se usan en Render
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("CLAVE_ASESOR", CLAVES["asesor"])
    monkeypatch.setenv("CLAVE_ANALISTA", CLAVES["analista"])
    return CLAVES


@pytest.fixture(scope="session")
def servicio():
    return obtener_servicio_modelo()


@pytest.fixture
def motor():
    """SQLite en memoria, creada con la migración real. Nunca usa DATABASE_URL."""
    motor = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    config = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    with motor.connect() as conexion:
        config.attributes["connection"] = conexion
        command.upgrade(config, "head")
        conexion.commit()
    yield motor
    motor.dispose()


@pytest.fixture
def anonimo(motor):
    """Sin sesión iniciada: como un solicitante en ÁNGEL."""

    def sesion_de_prueba():
        with Session(motor) as sesion:
            yield sesion

    app.dependency_overrides[obtener_sesion] = sesion_de_prueba
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _entrar(rol, demo):
    c = TestClient(app)  # usa la base y los modelos que preparó `anonimo`
    datos = {"rol": rol} if demo else {"clave": CLAVES[rol]}
    assert c.post("/api/sesion", json=datos).json()["rol"] == rol
    return c


@pytest.fixture
def cliente(anonimo, modo_demo):
    """Con sesión de asesor."""
    return _entrar("asesor", modo_demo)


@pytest.fixture
def analista(anonimo, modo_demo):
    return _entrar("analista", modo_demo)


@pytest.fixture
def casos(cliente):
    """Casos de ejemplo por id, listos para POST /evaluar (falta el modo)."""
    return {c.pop("id"): c for c in cliente.get("/api/casos-ejemplo").json()}
