import pytest


def test_politica(cliente, servicio):
    cuerpo = cliente.get("/api/politica").json()

    assert set(cuerpo) == {"bandas", "margen_revision", "costo_operativo", "pd_media"}  # sin G, L ni pesos
    assert [b["nombre"] for b in cuerpo["bandas"]] == list("ABCDE")
    assert [b["pd_max"] for b in cuerpo["bandas"][:-1]] == servicio.politica["bandas"]["cortes_pd"]
    assert (cuerpo["bandas"][0]["pd_min"], cuerpo["bandas"][-1]["pd_max"]) == (0, 1)
    assert (cuerpo["margen_revision"], cuerpo["costo_operativo"]) == (0.01, 0.06)
    assert cuerpo["pd_media"]["cliente_lc"] == pytest.approx(0.1435, abs=1e-4)
    assert cuerpo["pd_media"]["solicitud_nueva"] == pytest.approx(0.1447, abs=1e-4)
