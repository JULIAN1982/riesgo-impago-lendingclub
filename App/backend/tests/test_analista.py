"""Vista del analista: acceso con clave y explicación SHAP."""
import math

import pytest
from sqlalchemy.orm import Session

from app.tablas import Solicitud


@pytest.fixture
def evaluar(cliente, casos):
    def _evaluar(caso, modo="cliente_lc"):
        return cliente.post("/api/evaluar", json={"modo": modo, **casos[caso]}).json()

    return _evaluar


def url(solicitud):
    return f"/api/analista/solicitudes/{solicitud['id']}/explicacion"


def test_la_explicacion_es_solo_para_el_analista(anonimo, cliente, evaluar):
    for ruta in (url(evaluar("CTRL-01")), "/api/analista/solicitudes/999/explicacion"):
        assert anonimo.get(ruta).status_code == 401
        r = cliente.get(ruta)
        assert r.status_code == 403
        assert "solo para el analista" in r.json()["detail"]


@pytest.mark.parametrize(("modo", "conceptos"), [("cliente_lc", 24), ("solicitud_nueva", 23)])
def test_base_mas_contribuciones_da_la_pd(analista, evaluar, casos, modo, conceptos):
    for caso in casos:
        solicitud = evaluar(caso, modo)
        r = analista.get(url(solicitud))
        assert r.status_code == 200
        cuerpo = r.json()
        contribuciones = cuerpo["contribuciones"]
        logit = cuerpo["base"] + sum(c["contribucion"] for c in contribuciones)
        # SHAP usa precisión simple (float32): de ahí la tolerancia
        assert 1 / (1 + math.exp(-logit)) == pytest.approx(solicitud["pd"], rel=0, abs=1e-6)
        assert cuerpo["pd"] == solicitud["pd"]

        assert len({c["variable"] for c in contribuciones}) == len(contribuciones) == conceptos
        assert ("sub_grade" in {c["variable"] for c in contribuciones}) == (modo == "cliente_lc")
        efectos = [abs(c["contribucion"]) for c in contribuciones]
        assert efectos == sorted(efectos, reverse=True)


def test_valores_de_la_explicacion(analista, evaluar):
    cuerpo = analista.get(url(evaluar("CTRL-01"))).json()
    valores = {c["variable"]: c["valor"] for c in cuerpo["contribuciones"]}
    assert valores["sub_grade"] == "A3"
    assert valores["fico"] == 692
    assert valores["purpose"] == "debt_consolidation"
    assert valores["mths_since_recent_inq"] is None  # no informado
    assert valores["installment_to_income"] == pytest.approx(863.16 / (70000 / 12), abs=1e-4)


def test_solicitud_inexistente(analista):
    assert analista.get("/api/analista/solicitudes/999/explicacion").status_code == 404


def test_otra_version_del_modelo(analista, evaluar, motor):
    solicitud = evaluar("CTRL-01")
    with Session(motor) as sesion:
        sesion.get(Solicitud, solicitud["id"]).version_modelo = "xgboost+platt · 2020-01-01"
        sesion.commit()
    r = analista.get(url(solicitud))
    assert r.status_code == 409
    assert "otra versión" in r.json()["detail"]


def test_solo_el_analista_cambia_su_revision(cliente, analista, evaluar):
    solicitud = evaluar("CTRL-19")
    requisito = solicitud["requisitos"][3]
    assert requisito["nombre"] == "Revisión del analista"
    ruta = f"/api/solicitudes/{solicitud['id']}/requisitos/{requisito['id']}"
    cambio = {"estado": "completo"}

    assert cliente.patch(ruta, json=cambio).status_code == 403
    detalle = f"/api/solicitudes/{solicitud['id']}"
    assert cliente.get(detalle).json()["requisitos"][3]["estado"] == "en_espera"

    r = analista.patch(ruta, json=cambio)
    assert (r.status_code, r.json()["estado"]) == (200, "completo")
    assert cliente.get(detalle).json()["decision"] == "Revisar"


def test_las_demas_rutas_no_exponen_shap(cliente, evaluar):
    solicitud = evaluar("CTRL-01")
    respuestas = [solicitud, *(cliente.get(f"/api/{r}").json() for r in
                             (f"solicitudes/{solicitud['id']}", "formulario", "politica", "salud"))]
    respuestas.append(cliente.post("/api/solicitudes/buscar", json={}).json())
    for cuerpo in respuestas:
        assert "contribucion" not in str(cuerpo).lower()
        assert "shap" not in str(cuerpo).lower()
