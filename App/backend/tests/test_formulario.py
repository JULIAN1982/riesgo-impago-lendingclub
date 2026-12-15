def test_formulario(cliente):
    cuerpo = cliente.get("/api/formulario").json()
    campos = {c["nombre_en"]: c for c in cuerpo["campos"]}

    assert len(cuerpo["opciones"]["purpose"]) == 14
    assert len(cuerpo["opciones"]["home_ownership"]) == 4
    assert all(c["nombre_es"] and c["nombre_en"] for c in cuerpo["campos"])

    ingreso = campos["Annual income (USD)"]
    assert (ingreso["rango_min"], ingreso["rango_max"], ingreso["por_defecto"]) == (17464, 240000, 60000)
    dti = campos["Debt-to-income ratio, DTI (%)"]
    assert (dti["rango_min"], dti["rango_max"], dti["por_defecto"]) == (1.57, 34.51, 16.36)
    fico = campos["FICO score"]
    assert fico["variables"] == ["fico_range_low", "fico_range_high"]
    assert (fico["rango_min"], fico["rango_max"]) == (None, 797)
    subgrado = campos["LendingClub sub-grade"]
    assert subgrado["obligatorio"] and subgrado["modos"] == ["cliente_lc"]


def test_casos_ejemplo_solo_traen_entradas(cliente):
    casos = cliente.get("/api/casos-ejemplo").json()
    assert len(casos) == 20
    assert all(set(c) == {"id", "cliente", "monto", "tasa", "datos"} for c in casos)
    assert casos[0]["cliente"] == {
        "identificacion": "PRUEBA01",
        "nombre": "Cliente de prueba 01",
        "autorizacion_datos": True,
    }
