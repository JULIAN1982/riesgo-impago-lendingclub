"""ÁNGEL con un Claude simulado: se revisa cada petición que saldría hacia OpenRouter, sin red ni costo."""
import json
from datetime import datetime, timedelta

import httpx2
import openai
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.servicios.angel import proveedor
from app.servicios.angel.charla import CORTADA, MAX_VUELTAS, NO_PUEDO
from app.servicios.angel.privacidad import OMITIDO
from app.servicios.documentos.contenido import en_colombia
from app.tablas import MensajeAgente, Solicitud

NOMBRE, IDENTIFICACION = "José Ángel Ñáñez de la Ossa", "CC12345678"


def texto(*partes, fin="stop"):
    return [*({"content": p} for p in partes), fin]


def herramienta(nombre, argumentos="{}"):
    """Como llega de OpenRouter: razonamiento, nombre y argumentos por partes."""
    mitad = len(argumentos) // 2
    return [
        {"reasoning_details": [{"type": "reasoning.text", "index": 0, "text": "Debo "}]},
        {"reasoning_details": [{"type": "reasoning.text", "index": 0, "text": "consultar"}]},
        {"reasoning_details": [{"type": "reasoning.text", "index": 0, "signature": "firma"}]},
        {"tool_calls": [{"index": 0, "id": "llamada_1", "type": "function", "function": {"name": nombre, "arguments": ""}}]},
        {"tool_calls": [{"index": 0, "function": {"arguments": argumentos[:mitad]}}]},
        {"tool_calls": [{"index": 0, "function": {"arguments": argumentos[mitad:]}}]},
        "tool_calls",
    ]


class ClaudeSimulado:
    def __init__(self):
        self.turnos = []
        self.peticiones = []

    def responder(self, peticion):
        self.peticiones.append(json.loads(peticion.content))
        turno = self.turnos.pop(0)
        if isinstance(turno, int):
            return httpx2.Response(turno, json={"error": {"code": turno, "message": "fallo en inglés"}})
        if isinstance(turno, Exception):
            raise turno
        base = {"id": "gen-1", "object": "chat.completion.chunk", "created": 1, "model": "simulado"}
        lineas = [": OPENROUTER PROCESSING"]
        for parte in turno:
            if isinstance(parte, dict) and "error" in parte:
                lineas.append(f"data: {json.dumps({**base, 'choices': [], **parte})}")
                continue
            delta, fin = ({}, parte) if isinstance(parte, str) else (parte, None)
            opcion = {"index": 0, "delta": delta, "finish_reason": fin}
            lineas.append(f"data: {json.dumps({**base, 'choices': [opcion]})}")
            if fin:
                uso = {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15, "cost": 0.00001}
                lineas.append(f"data: {json.dumps({**base, 'choices': [opcion], 'usage': uso})}")
        contenido = "\n\n".join([*lineas, "data: [DONE]", ""])
        return httpx2.Response(200, text=contenido, headers={"Content-Type": "text/event-stream"})

    def resultado(self, peticion=-1):
        """Lo que la herramienta le entregó al modelo."""
        return json.loads(self.peticiones[peticion]["messages"][-1]["content"])


@pytest.fixture
def claude(monkeypatch):
    simulado = ClaudeSimulado()
    conexion = openai.OpenAI(
        api_key="clave-de-prueba",
        base_url=proveedor.URL,
        max_retries=0,
        http_client=httpx2.Client(transport=httpx2.MockTransport(simulado.responder)),
    )
    monkeypatch.setenv("OPENROUTER_API_KEY", "clave-de-prueba")
    monkeypatch.setattr(proveedor, "_cliente", lambda clave: conexion)
    return simulado


@pytest.fixture
def evaluar(cliente, casos):
    def _evaluar(decision="Revisar"):
        persona = {"identificacion": IDENTIFICACION, "nombre": NOMBRE, "autorizacion_datos": True}
        for caso in casos.values():
            s = cliente.post("/api/evaluar", json={"modo": "cliente_lc", **caso, "cliente": persona}).json()
            if s["decision"] == decision:
                return s
        raise AssertionError(f"Ningún caso termina en {decision}")

    return _evaluar


@pytest.fixture
def preguntar(anonimo):
    def _preguntar(mensaje="Hola", solicitud=None, conversacion=None):
        cuerpo = {"mensaje": mensaje, "conversacion_id": conversacion}
        if solicitud:
            cuerpo["solicitud"] = {"solicitud_id": solicitud["id"], "identificacion": IDENTIFICACION}
        r = anonimo.post("/api/agente", json=cuerpo)
        assert r.status_code == 200, r.text
        assert r.headers["content-type"].startswith("text/event-stream")
        eventos = []
        for bloque in r.text.strip().split("\n\n"):
            nombre, datos = bloque.split("\n")
            eventos.append((nombre.removeprefix("event: "), json.loads(datos.removeprefix("data: "))))
        final, datos = eventos[-1]
        assert all(nombre == "texto" for nombre, _ in eventos[:-1])
        return "".join(d["texto"] for _, d in eventos[:-1]), final, datos

    return _preguntar


def guardados(motor):
    with Session(motor) as sesion:
        return [(m.rol, m.contenido) for m in sesion.scalars(select(MensajeAgente).order_by(MensajeAgente.id))]


def test_peticion_a_openrouter(claude, preguntar, monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "modelo/de-prueba")
    monkeypatch.setenv("LLM_MAX_TOKENS", "1234")
    monkeypatch.setenv("LLM_TEMPERATURE", "0.2")
    claude.turnos = [texto("Hola, ", "¿qué quieres saber?")]
    respuesta, final, datos = preguntar()
    assert respuesta == "Hola, ¿qué quieres saber?"
    assert final == "fin" and len(datos["conversacion_id"]) == 36
    peticion = claude.peticiones[0]
    assert peticion["model"] == "modelo/de-prueba"
    assert peticion["max_tokens"] == 1234
    assert peticion["temperature"] == 0.2
    assert peticion["stream"] is True
    assert peticion["provider"] == {"data_collection": "deny"}
    assert peticion["messages"][0]["role"] == "system"


def test_sin_temperatura_configurada_no_se_envia(claude, preguntar):
    claude.turnos = [texto("Hola.")]
    preguntar()
    assert "temperature" not in claude.peticiones[0]


def test_consulta_una_herramienta_y_devuelve_el_razonamiento(claude, evaluar, preguntar):
    s = evaluar()
    claude.turnos = [herramienta("estado_solicitud"), texto("Está en revisión.")]
    respuesta, _, _ = preguntar("¿Cómo va?", s)
    assert respuesta == "Está en revisión."
    assert claude.resultado() == {"decision": "En revisión manual", "banda": s["banda"], "mensaje": s["mensaje"]}
    llamada, resultado = claude.peticiones[1]["messages"][-2:]
    assert llamada["reasoning_details"] == [
        {"type": "reasoning.text", "index": 0, "text": "Debo consultar", "signature": "firma"}
    ]
    assert resultado["tool_call_id"] == llamada["tool_calls"][0]["id"] == "llamada_1"


def test_requisitos_con_su_estado_actual(cliente, claude, evaluar, preguntar):
    s = evaluar()
    primero, *otros = s["requisitos"]
    cliente.patch(f"/api/solicitudes/{s['id']}/requisitos/{primero['id']}", json={"estado": "completo"})
    claude.turnos = [herramienta("requisitos_pendientes"), texto("Te faltan tres.")]
    preguntar("¿Qué me falta?", s)
    resultado = claude.resultado()
    assert resultado["completos"] == [primero["nombre"]]
    assert [r["nombre"] for r in resultado["faltan"]] == [r["nombre"] for r in otros]
    assert resultado["faltan"][-1] == {"nombre": "Revisión del analista", "estado": "en espera"}


def test_cifras_del_plan_y_del_abono(claude, preguntar):
    claude.turnos = [herramienta("plan_de_pagos", '{"monto": 12000, "tasa": 11.5}'), texto("Listo.")]
    preguntar()
    plan = claude.resultado()
    assert (plan["cuota_mensual"], plan["total_intereses"], plan["total_a_pagar"]) == ("$395,71", "$2.245,63", "$14.245,63")
    assert plan["cuotas"][0] == [1, "$395,71", "$115,00", "$280,71", "$11.719,29"]
    assert plan["cuotas"][35][1] == "$395,78"

    argumentos = '{"monto": 12000, "tasa": 11.5, "abono": 1000, "cuota_numero": 12}'
    claude.turnos = [herramienta("simular_abono", argumentos), texto("Listo.")]
    preguntar()
    abono = claude.resultado()
    assert abono["ultima_cuota_con_abono"] == 33
    assert abono["intereses_con_abono"] == "$2.001,50"
    assert abono["total_a_pagar_con_abono"] == "$14.001,50"
    assert abono["ahorro_en_intereses"] == "$244,13"


def test_el_plan_usa_los_valores_de_la_solicitud(claude, evaluar, preguntar):
    s = evaluar("Rechazar")
    claude.turnos = [herramienta("plan_de_pagos"), texto("Listo.")]
    preguntar("¿Cuánto pago?", s)
    plan = claude.resultado()
    assert plan["cuota_mensual"] == f"${s['cuota']:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    assert plan["nota"] == "Es una simulación: la solicitud no fue aprobada"


def test_en_un_rechazo_no_llega_nada_sobre_requisitos(claude, evaluar, preguntar):
    s = evaluar("Rechazar")
    claude.turnos = [
        herramienta("estado_solicitud"), herramienta("consultar_politica"), herramienta("requisitos_pendientes"), texto("Listo."),
    ]
    preguntar("¿Cuándo puedo volver a solicitar?", s)

    estado, politica, requisitos = (claude.resultado(i) for i in (1, 2, 3))
    fecha = en_colombia(datetime.fromisoformat(s["fecha"])) + timedelta(days=90)
    assert estado["puede_volver_a_solicitar_desde"] == fecha.strftime("%d/%m/%Y")
    assert "requisito" not in json.dumps([estado, politica])
    assert set(requisitos) == {"error"}

    sistema = claude.peticiones[0]["messages"][0]["content"]
    general, rechazo = sistema.split("# La solicitud no fue aprobada")
    assert "requisito" not in general.lower()
    for ofrece in ("nunca los menciones", "fecha desde la que puede volver a solicitar", "cómo funciona la revisión", "plan de pagos"):
        assert ofrece in rechazo
    herramientas = json.dumps(claude.peticiones[0]["tools"], ensure_ascii=False)
    assert "requisito" not in herramientas.lower()


@pytest.mark.parametrize("decision", ["Aprobar", "Revisar"])
def test_en_las_demas_decisiones_si_se_explican_los_requisitos(claude, evaluar, preguntar, decision):
    claude.turnos = [herramienta("estado_solicitud"), texto("Listo.")]
    preguntar("¿Cómo va?", evaluar(decision))
    assert "puede_volver_a_solicitar_desde" not in claude.resultado()
    assert "requisitos_pendientes" in [h["function"]["name"] for h in claude.peticiones[0]["tools"]]
    sistema = claude.peticiones[0]["messages"][0]["content"]
    assert "# Requisitos" in sistema and "# La solicitud no fue aprobada" not in sistema


def test_la_politica_no_trae_pesos_ni_parametros_por_grado(claude, preguntar):
    claude.turnos = [herramienta("consultar_politica"), texto("Listo.")]
    preguntar()
    politica = claude.resultado()
    assert politica["bandas_segun_pd"]["A"] == "hasta 6,91 %"
    assert politica["bandas_segun_pd"]["B"] == "más de 6,91 % y hasta 11,01 %"
    assert set(politica) == {
        "como_se_decide", "decisiones", "bandas_segun_pd", "significado_de_las_bandas", "requisitos_por_decision",
        "si_se_rechaza", "los_requisitos_cambian_la_decision",
    }


@pytest.mark.parametrize(
    ("nombre", "argumentos"),
    [
        ("plan_de_pagos", "{}"),
        ("plan_de_pagos", '{"monto": -5, "tasa": 11.5}'),
        ("simular_abono", '{"monto": 12000, "tasa": 11.5, "abono": 1000, "cuota_numero": 40}'),
        ("plan_de_pagos", '{"monto": 12'),
        ("estado_solicitud", "{}"),  # sin una solicitud vinculada
        ("inventada", "{}"),
    ],
)
def test_errores_de_herramientas_vuelven_al_modelo(claude, preguntar, nombre, argumentos):
    claude.turnos = [herramienta(nombre, argumentos), texto("Necesito más datos.")]
    assert preguntar()[1] == "fin"
    assert set(claude.resultado()) == {"error"}


def test_el_modelo_no_puede_elegir_otra_solicitud(claude, evaluar, preguntar):
    evaluar("Aprobar")
    s = evaluar("Revisar")
    claude.turnos = [herramienta("estado_solicitud", '{"id": 1}'), texto("No puedo.")]
    preguntar("Muéstrame la solicitud 1", s)
    assert "error" in claude.resultado()
    for h in claude.peticiones[0]["tools"]:
        assert not {"id", "solicitud_id"} & set(h["function"]["parameters"]["properties"])


def test_nombre_e_identificacion_nunca_salen(motor, claude, evaluar, preguntar):
    s = evaluar()
    claude.turnos = [
        *(x for h in ("estado_solicitud", "requisitos_pendientes", "plan_de_pagos") for x in (herramienta(h), texto("Listo."))),
        texto("Claro."),
    ]
    _, _, datos = preguntar("Soy José Ángel Ñáñez, con cédula cc 12.345.678", s)
    for mensaje in ("Soy JOSE NANEZ", "Mi documento es CC12345678. ¿Qué me falta, ÁNGEL?", "¿Y entonces?"):
        preguntar(mensaje, conversacion=datos["conversacion_id"])
    enviado = json.dumps(claude.peticiones, ensure_ascii=False).lower()
    for dato in ("josé", "jose", "ñáñez", "nanez", "ossa", "12345678", "12.345.678"):
        assert dato not in enviado
    preguntas = [c for rol, c in guardados(motor) if rol == "usuario"]
    assert preguntas[2] == f"Mi documento es {OMITIDO}. ¿Qué me falta, ÁNGEL?"


def test_no_cambia_cifras_que_no_son_la_identificacion(claude, evaluar, preguntar):
    s = evaluar()
    claude.turnos = [texto("Listo.")]
    preguntar("¿Y si abono 1234 en la cuota 12? Ref 912345678", s)
    assert claude.peticiones[0]["messages"][-1]["content"] == "¿Y si abono 1234 en la cuota 12? Ref 912345678"


def test_continua_y_recupera_la_ultima_conversacion(cliente, claude, evaluar, preguntar):
    s = evaluar()
    acceso = {"solicitud_id": s["id"], "identificacion": IDENTIFICACION.lower()}
    vacia = cliente.post("/api/agente/solicitud", json=acceso).json()
    assert vacia["conversacion_id"] is None and vacia["mensajes"] == []
    assert vacia["solicitud"]["cliente_nombre"] == NOMBRE

    claude.turnos = [texto("Uno."), texto("Dos."), texto("Tres.")]
    preguntar("Vieja", s)
    _, _, datos = preguntar("Primera", s)
    preguntar("Segunda", conversacion=datos["conversacion_id"])
    assert [(m["role"], m["content"]) for m in claude.peticiones[2]["messages"][1:]] == [
        ("user", "Primera"), ("assistant", "Dos."), ("user", "Segunda"),
    ]
    abierta = cliente.post("/api/agente/solicitud", json=acceso).json()
    assert abierta["conversacion_id"] == datos["conversacion_id"]
    assert [m["contenido"] for m in abierta["mensajes"]] == ["Primera", "Dos.", "Segunda", "Tres."]


@pytest.mark.parametrize("cambio", [{"identificacion": "otra123"}, {"identificacion": None}, {"solicitud_id": 999}])
def test_no_abre_una_solicitud_sin_su_identificacion(anonimo, claude, evaluar, cambio):
    acceso = {"solicitud_id": evaluar()["id"], "identificacion": IDENTIFICACION, **cambio}
    abrir = anonimo.post("/api/agente/solicitud", json=acceso)
    conversar = anonimo.post("/api/agente", json={"mensaje": "Hola", "solicitud": acceso})
    assert abrir.status_code == conversar.status_code == 404
    assert abrir.json() == conversar.json()
    assert claude.peticiones == []


def test_con_sesion_basta_el_numero(anonimo, cliente, evaluar):
    """El enlace de Evaluar e Historial va sin identificación, para que no quede en el navegador después de salir."""
    acceso = {"solicitud_id": evaluar()["id"]}
    assert cliente.post("/api/agente/solicitud", json=acceso).json()["solicitud"]["cliente_nombre"] == NOMBRE
    assert cliente.post("/api/agente/solicitud", json={**acceso, "identificacion": "OTRA1"}).status_code == 404
    assert anonimo.post("/api/agente/solicitud", json=acceso).status_code == 404


def test_solicitud_antigua_sin_identificacion(anonimo, cliente, motor, evaluar):
    s = evaluar()
    with Session(motor) as sesion:
        sesion.get(Solicitud, s["id"]).cliente_identificacion = None
        sesion.commit()

    def abrir(quien, identificacion):
        acceso = {"solicitud_id": s["id"], "identificacion": identificacion}
        return quien.post("/api/agente/solicitud", json=acceso).status_code

    assert abrir(cliente, None) == 200  # solo con una sesión iniciada
    assert abrir(cliente, "12345") == 404
    assert abrir(anonimo, None) == abrir(anonimo, "") == 404


def test_conversacion_inexistente(cliente, claude):
    r = cliente.post("/api/agente", json={"mensaje": "Hola", "conversacion_id": "0" * 32})
    assert r.status_code == 404


@pytest.mark.parametrize("modo_demo", [False, True], indirect=True)
def test_limites(cliente, motor, claude, preguntar, monkeypatch):
    def enviar(mensaje, conversacion=None):
        return cliente.post("/api/agente", json={"mensaje": mensaje, "conversacion_id": conversacion})

    assert cliente.get("/api/agente").json() == {"disponible": True, "max_caracteres": 500}
    assert enviar("   ").status_code == 422
    largo = enviar("a" * 501)
    assert largo.status_code == 422 and "500 caracteres" in largo.json()["detail"]

    monkeypatch.setenv("ANGEL_MAX_PREGUNTAS", "2")
    claude.turnos = [texto("Sí.") for _ in range(5)]
    _, _, datos = preguntar("a" * 500)
    preguntar("Dos", conversacion=datos["conversacion_id"])
    tercera = enviar("Tres", datos["conversacion_id"])
    assert tercera.status_code == 429 and "2 preguntas" in tercera.json()["detail"]

    monkeypatch.setenv("ANGEL_MAX_DIARIO", "2")
    otra = enviar("Hola")
    assert otra.status_code == 429 and "mañana" in otra.json()["detail"]
    with Session(motor) as sesion:  # las de ayer no cuentan
        for m in sesion.scalars(select(MensajeAgente)):
            m.fecha -= timedelta(days=1)
        sesion.commit()
    assert preguntar("Hola")[1] == "fin"
    assert len(claude.peticiones) == 3


def test_sin_clave_el_resto_de_la_app_sigue(cliente, evaluar):
    r = cliente.post("/api/agente", json={"mensaje": "Hola"})
    assert r.status_code == 503 and "ÁNGEL no está disponible" in r.json()["detail"]
    assert cliente.get("/api/agente").json()["disponible"] is False
    assert evaluar()["pd"] > 0


@pytest.mark.parametrize(
    ("fallo", "mensaje"),
    [
        (401, proveedor.SIN_SERVICIO),
        (402, proveedor.SIN_SERVICIO),
        (403, proveedor.SIN_SERVICIO),
        (429, proveedor.OCUPADO),
        (502, proveedor.SIN_CONEXION),
        (httpx2.ConnectError("sin red"), proveedor.SIN_CONEXION),
        (httpx2.ReadTimeout("lento"), proveedor.SIN_CONEXION),
        ([{"content": "Tu cuota"}, {"error": {"code": 502, "message": "cayó"}}], proveedor.SIN_CONEXION),
        ([{"error": {"code": 429, "message": "cupo"}}], proveedor.OCUPADO),
    ],
)
def test_fallos_de_openrouter(motor, claude, preguntar, fallo, mensaje):
    claude.turnos = [fallo]
    _, final, datos = preguntar()
    assert (final, datos) == ("error", {"mensaje": mensaje})
    assert guardados(motor) == []  # no cuenta para los límites


def test_respuesta_cortada_se_avisa(motor, claude, preguntar):
    claude.turnos = [texto("Tu plan", fin="length"), [{"reasoning": "pensando"}, "length"]]
    assert preguntar()[0] == "Tu plan" + CORTADA
    assert guardados(motor)[1] == ("angel", "Tu plan" + CORTADA)
    respuesta, final, _ = preguntar()
    assert (respuesta, final) == ("", "error")


def test_respuesta_bloqueada_por_el_proveedor(claude, preguntar):
    claude.turnos = [["content_filter"]]
    assert preguntar()[:2] == (NO_PUEDO, "fin")


def test_no_consulta_herramientas_sin_fin(claude, preguntar):
    claude.turnos = [*(herramienta("consultar_politica") for _ in range(MAX_VUELTAS)), texto("Listo.")]
    assert preguntar()[0] == "Listo."
    assert [p["tool_choice"] for p in claude.peticiones] == ["auto"] * MAX_VUELTAS + ["none"]
