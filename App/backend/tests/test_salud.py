from app.servicios.modelo import obtener_servicio_modelo


def test_salud(cliente):
    respuesta = cliente.get("/api/salud")

    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "ok"
    assert cuerpo["version_modelo"] == {
        "cliente_lc": "xgboost+platt · 2026-12-15",
        "solicitud_nueva": "xgboost_sin_subgrado+platt · 2026-12-15",
    }


def test_modelos_se_cargan_una_sola_vez(cliente):
    cliente.get("/api/salud")
    cliente.get("/api/salud")
    assert cliente.app.state.servicio_modelo is obtener_servicio_modelo()
    assert obtener_servicio_modelo.cache_info().misses == 1
