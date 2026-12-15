"""Limpieza diaria de la demostración: borra lo de los visitantes y deja los 20 casos."""
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.servicios import limpieza
from app.tablas import ControlLimpieza, MensajeAgente, RequisitoSolicitud, Solicitud

con_demo = pytest.mark.parametrize("modo_demo", [True], indirect=True)
VISITANTE = {"identificacion": "VISITA1", "nombre": "Visitante ficticio", "autorizacion_datos": True}


@pytest.fixture
def reloj(monkeypatch):
    """Hora UTC que ve la limpieza. Empieza a las 23:30 del 10 de marzo en Colombia."""

    class Reloj:
        ahora = datetime(2027, 3, 11, 4, 30, tzinfo=timezone.utc)

    monkeypatch.setattr(limpieza, "ahora_utc", lambda: Reloj.ahora)
    return Reloj


@pytest.fixture
def encendida(monkeypatch, reloj):
    """Debe pedirse antes que `cliente`, que hace la primera petición."""
    monkeypatch.setenv("LIMPIEZA_DIARIA", "true")
    return reloj


def listar(c):
    return c.post("/api/solicitudes/buscar", json={"tamano": 100}).json()["elementos"]


def visitar(c, casos):
    return c.post("/api/evaluar", json={"modo": "cliente_lc", **casos["CTRL-02"], "cliente": VISITANTE}).json()


@con_demo
def test_la_primera_peticion_carga_los_20_casos(encendida, cliente, servicio):
    guardadas = listar(cliente)
    assert sorted(s["id"] for s in guardadas) == list(range(1, 21))
    for s in guardadas:
        esperado = servicio.casos_control[s["id"] - 1]["esperado_con_subgrado"]
        assert s["pd"] == pytest.approx(esperado["pd"], abs=1e-9)
        assert (s["decision"], s["cliente_identificacion"]) == (esperado["decision"], f"PRUEBA{s['id']:02}")


@con_demo
def test_al_cambiar_el_dia_en_colombia_borra_lo_de_los_visitantes(encendida, cliente, casos, motor):
    s = visitar(cliente, casos)
    caso = next(c for c in listar(cliente) if c["decision"] == "Aprobar" and c["id"] <= 20)
    requisito = cliente.get(f"/api/solicitudes/{caso['id']}").json()["requisitos"][0]
    ruta = f"/api/solicitudes/{caso['id']}/requisitos/{requisito['id']}"
    assert cliente.patch(ruta, json={"estado": "completo"}).status_code == 200
    with Session(motor) as sesion:
        for solicitud_id in (s["id"], caso["id"], None):
            sesion.add(MensajeAgente(conversacion_id="c", solicitud_id=solicitud_id, rol="usuario", contenido="Hola"))
        sesion.commit()

    encendida.ahora += timedelta(minutes=29)  # 23:59 en Colombia, aunque en UTC ya es otro día
    assert len(listar(cliente)) == 21

    encendida.ahora += timedelta(minutes=1)  # medianoche
    assert cliente.get(f"/api/solicitudes/{s['id']}").status_code == 404  # borra antes de responder
    assert sorted(x["id"] for x in listar(cliente)) == list(range(1, 21))
    detalle = cliente.get(f"/api/solicitudes/{caso['id']}").json()
    assert detalle["requisitos"][0]["estado"] == "pendiente"
    assert detalle["fecha"].startswith("2027-03-11T05:00")
    with Session(motor) as sesion:
        assert sesion.scalar(select(func.count()).select_from(MensajeAgente)) == 0
        huerfanos = select(func.count()).where(RequisitoSolicitud.solicitud_id.not_in(select(Solicitud.id)))
        assert sesion.scalar(huerfanos) == 0

    visitar(cliente, casos)
    encendida.ahora += timedelta(hours=23)
    assert len(listar(cliente)) == 21  # una sola vez al día


@con_demo
def test_al_despertar_el_mismo_dia_no_borra(encendida, cliente, casos):
    visitar(cliente, casos)
    cliente.app.state.dia_limpio = None  # como después de reiniciar el servicio
    assert len(listar(cliente)) == 21


@con_demo
def test_el_solicitante_tambien_la_activa(encendida, anonimo, motor):
    anonimo.get("/api/salud")
    with Session(motor) as sesion:
        assert sesion.get(ControlLimpieza, 1).dia is None  # la revisión de Render no toca la base
    anonimo.get("/api/agente")
    with Session(motor) as sesion:
        assert sesion.scalar(select(func.count()).select_from(Solicitud)) == 20


@con_demo
def test_otra_version_del_modelo_evalua_de_nuevo_los_casos(encendida, analista, motor):
    with Session(motor) as sesion:
        for s in sesion.scalars(select(Solicitud)):
            s.version_modelo = "anterior"
        sesion.commit()
    encendida.ahora += timedelta(days=1)
    guardadas = listar(analista)
    assert len(guardadas) == 20
    assert analista.get(f"/api/analista/solicitudes/{guardadas[0]['id']}/explicacion").status_code == 200


@con_demo
def test_nunca_borra_una_base_que_ya_tenia_solicitudes(reloj, cliente, casos, monkeypatch, motor):
    visitar(cliente, casos)
    monkeypatch.setenv("LIMPIEZA_DIARIA", "true")  # encendida por error en la base local
    r = cliente.get("/api/sesion")
    assert r.status_code == 503 and "base vacía" in r.json()["detail"]
    with Session(motor) as sesion:
        assert sesion.scalar(select(func.count()).select_from(Solicitud)) == 1


@con_demo
def test_si_falla_no_borra_nada_y_lo_reintenta(encendida, cliente, casos, monkeypatch, motor):
    visitar(cliente, casos)
    encendida.ahora += timedelta(days=1)

    def fallar(*_):
        raise RuntimeError

    with monkeypatch.context() as m:
        m.setattr(limpieza, "_restaurar", fallar)
        with pytest.raises(RuntimeError):
            listar(cliente)
    with Session(motor) as sesion:
        assert sesion.scalar(select(func.count()).select_from(Solicitud)) == 21
    assert len(listar(cliente)) == 20


@pytest.mark.parametrize(
    ("modo_demo", "valor"), [(False, "true"), (True, None), (True, ""), (True, "si"), (True, "false")],
    indirect=["modo_demo"],
)
def test_apagada_no_borra(reloj, cliente, casos, monkeypatch, valor):
    """Solo con "true" y en modo demostración."""
    monkeypatch.delenv("LIMPIEZA_DIARIA", raising=False) if valor is None else monkeypatch.setenv("LIMPIEZA_DIARIA", valor)
    visitar(cliente, casos)
    reloj.ahora += timedelta(days=2)
    assert len(listar(cliente)) == 1
