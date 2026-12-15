from datetime import datetime, timedelta, timezone

import pytest

APROBAR, REVISAR, RECHAZAR = "CTRL-01", "CTRL-19", "CTRL-17"
CAMPOS_EVALUAR = {
    "id", "fecha", "cliente_identificacion", "cliente_nombre", "autorizacion_datos", "fecha_autorizacion", "modo", "proposito", "monto", "tasa", "cuota", "pd", "banda", "grado", "grado_deducido", "decision",
    "ganancia_esperada", "version_modelo", "mensaje", "aviso", "requisitos",
}


@pytest.fixture
def evaluar(cliente, casos):
    def _evaluar(caso, modo="cliente_lc", **cambios):
        r = cliente.post("/api/evaluar", json={"modo": modo, **casos[caso], **cambios})
        assert r.status_code == 200, r.text
        return r.json()

    return _evaluar


def test_evaluar_reproduce_los_casos_de_control(evaluar, servicio):
    """La API recalcula la cuota con el monto y la tasa, y la PD sigue siendo la misma."""
    for caso in servicio.casos_control:
        con, sin = caso["esperado_con_subgrado"], caso["esperado_sin_subgrado"]
        r = evaluar(caso["id"])
        assert r["pd"] == pytest.approx(con["pd"], rel=0, abs=1e-9)
        assert (r["banda"], r["grado"], r["decision"]) == (con["banda"], con["grado"], con["decision"])
        r = evaluar(caso["id"], "solicitud_nueva")
        assert r["pd"] == pytest.approx(sin["pd"], rel=0, abs=1e-9)
        assert r["banda"] == sin["banda"]


def test_respuesta_de_cada_modo(evaluar):
    r = evaluar("CTRL-11")
    assert set(r) == CAMPOS_EVALUAR
    assert (r["grado"], r["grado_deducido"], r["aviso"]) == ("C", False, None)
    assert r["version_modelo"] == "xgboost+platt · 2026-12-15"

    r = evaluar("CTRL-11", "solicitud_nueva")  # tasa 11,99 %
    assert (r["grado"], r["grado_deducido"], r["aviso"]) == ("B", True, None)
    assert r["version_modelo"] == "xgboost_sin_subgrado+platt · 2026-12-15"


def test_aviso_de_tasa_solo_en_solicitud_nueva(evaluar, cliente):
    r = evaluar("CTRL-11", "solicitud_nueva", tasa=5)
    assert r["aviso"].startswith("La tasa ingresada está fuera del rango observado")
    assert cliente.get(f"/api/solicitudes/{r['id']}").json()["aviso"] == r["aviso"]
    assert evaluar("CTRL-11", tasa=5)["aviso"] is None


@pytest.mark.parametrize(
    ("caso", "decision", "mensaje", "requisitos"),
    [
        (APROBAR, "Aprobar", "Tu solicitud fue aprobada. Para el desembolso falta:",
         [("Verificación de identidad", "pendiente"), ("Firma del contrato", "pendiente")]),
        (REVISAR, "Revisar", "Tu solicitud está en revisión manual. Para que un analista la cierre falta:",
         [("Verificación de identidad", "pendiente"),
          ("Soporte de ingresos (certificado laboral o declaración de renta)", "pendiente"),
          ("Extractos bancarios de los últimos 3 meses", "pendiente"),
          ("Revisión del analista", "en_espera")]),
        (RECHAZAR, "Rechazar",
         "La solicitud no cumple la política de crédito en este momento. Puedes volver a solicitar en 90 días.", []),
    ],
)
def test_requisitos_por_decision(evaluar, caso, decision, mensaje, requisitos):
    r = evaluar(caso)
    assert (r["decision"], r["mensaje"]) == (decision, mensaje)
    assert [(q["nombre"], q["estado"]) for q in r["requisitos"]] == requisitos


CLIENTE = {"identificacion": "CC1020304", "nombre": "Ana María Ñáñez", "autorizacion_datos": True}


def test_campos_faltantes_se_aceptan(cliente):
    cuerpo = {"cliente": CLIENTE, "modo": "solicitud_nueva", "datos": {}, "monto": 10000, "tasa": 12}
    assert cliente.post("/api/evaluar", json=cuerpo).status_code == 200


@pytest.mark.parametrize(
    ("cambio", "campo"),
    [
        ({"datos": {}}, ""),  # sin subgrado en cliente_lc
        ({"datos": {"sub_grade": "H1"}}, "datos.sub_grade"),
        ({"datos": {"sub_grade": "A1", "purpose": "yate"}}, "datos.purpose"),
        ({"datos": {"sub_grade": "A1", "annual_inc": -1}}, "datos.annual_inc"),
        ({"datos": {"sub_grade": "A1", "ingreso": 1}}, "datos.ingreso"),
        ({"monto": 0}, "monto"),
        ({"tasa": None}, "tasa"),
        ({"modo": "otro"}, "modo"),
    ],
)
def test_evaluar_rechaza_entradas_invalidas(cliente, cambio, campo):
    cuerpo = {"cliente": CLIENTE, "modo": "cliente_lc", "datos": {"sub_grade": "A1"}, "monto": 10000, "tasa": 8, **cambio}
    r = cliente.post("/api/evaluar", json=cuerpo)
    assert r.status_code == 422
    assert r.json()["detail"][0]["campo"] == campo
    assert r.json()["detail"][0]["mensaje"] != "Valor no válido"
    assert cliente.post("/api/solicitudes/buscar", json={}).json()["total"] == 0


def test_detalle(evaluar, cliente):
    creada = evaluar(REVISAR)
    detalle = cliente.get(f"/api/solicitudes/{creada['id']}").json()
    entrada = detalle.pop("entrada")
    assert detalle == creada
    assert entrada["sub_grade"] == "E4"
    assert entrada["int_rate"] == 19.99
    assert cliente.get("/api/solicitudes/999").status_code == 404


def test_historial_filtros_y_paginacion(evaluar, cliente):
    ids = [evaluar(APROBAR)["id"], evaluar(RECHAZAR)["id"], evaluar(APROBAR, "solicitud_nueva")["id"]]

    def buscar(**filtros):
        r = cliente.post("/api/solicitudes/buscar", json=filtros)
        assert r.status_code == 200, r.text
        return r.json()["total"], [s["id"] for s in r.json()["elementos"]]

    assert buscar() == (3, ids[::-1])
    assert buscar(tamano=2, pagina=2) == (3, [ids[0]])
    assert buscar(decision="Rechazar") == (1, [ids[1]])
    assert buscar(modo="solicitud_nueva") == (1, [ids[2]])
    assert buscar(banda="A", modo="cliente_lc") == (1, [ids[0]])

    # Fechas en hora de Colombia: deben compararse bien con las guardadas en UTC
    ahora = datetime.now(timezone(timedelta(hours=-5)))
    hace_un_minuto, en_un_minuto = ahora - timedelta(minutes=1), ahora + timedelta(minutes=1)
    assert buscar(desde=hace_un_minuto.isoformat(), hasta=en_un_minuto.isoformat())[0] == 3
    assert buscar(desde=en_un_minuto.isoformat())[0] == 0
    assert buscar(hasta=hace_un_minuto.isoformat())[0] == 0


def test_cambiar_requisito(evaluar, cliente):
    creada = evaluar(REVISAR)
    url = f"/api/solicitudes/{creada['id']}"
    identidad = creada["requisitos"][0]

    r = cliente.patch(f"{url}/requisitos/{identidad['id']}", json={"estado": "completo"})
    assert (r.status_code, r.json()["estado"]) == (200, "completo")
    despues = cliente.get(url).json()
    assert despues["requisitos"][0]["estado"] == "completo"
    assert despues["decision"] == "Revisar"

    assert cliente.patch(f"{url}/requisitos/{identidad['id']}", json={"estado": "listo"}).status_code == 422

    otra = evaluar(APROBAR)  # un requisito solo se cambia desde su propia solicitud
    ajeno = f"/api/solicitudes/{otra['id']}/requisitos/{identidad['id']}"
    assert cliente.patch(ajeno, json={"estado": "pendiente"}).status_code == 404
