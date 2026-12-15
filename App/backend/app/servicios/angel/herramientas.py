"""Herramientas de ÁNGEL. El modelo no calcula cifras: las recibe ya calculadas y con formato.

La solicitud la fija el servidor. Ninguna herramienta recibe su número, así que el modelo no puede consultar otra.
Ninguna entrega datos del cliente ni pesos por variable (CLAUDE.md, secciones 8 y 14).
"""
import json
from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.esquemas import Monto, Tasa
from app.servicios.documentos.contenido import ESTADOS_SOLICITUD, dinero, en_colombia, mensaje_de_estado, tasa_en_texto
from app.servicios.modelo import PLAZO_MESES, ServicioModelo
from app.servicios.pagos import calcular_plan
from app.servicios.requisitos import DIAS_PARA_VOLVER, MENSAJES, REQUISITOS
from app.tablas import Solicitud

_ESTADOS = {"pendiente": "pendiente", "completo": "completo", "en_espera": "en espera"}


@dataclass(frozen=True)
class Contexto:
    solicitud: Solicitud | None
    servicio: ServicioModelo

    @property
    def rechazada(self) -> bool:
        return self.solicitud is not None and self.solicitud.decision == "Rechazar"


class _SinDatos(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _Credito(BaseModel):
    model_config = ConfigDict(extra="forbid")

    monto: Monto | None = None
    tasa: Tasa | None = None


class _Abono(_Credito):
    abono: Monto
    cuota_numero: Annotated[int, Field(ge=1, le=PLAZO_MESES)]


class _FaltaDato(Exception):
    pass


def _credito(datos: _Credito, solicitud: Solicitud | None) -> tuple[float, float, dict[str, Any]]:
    """Monto y tasa pedidos o, si faltan, los de la solicitud."""
    monto = datos.monto if datos.monto is not None or solicitud is None else solicitud.monto
    tasa = datos.tasa if datos.tasa is not None or solicitud is None else solicitud.tasa
    if monto is None or tasa is None:
        raise _FaltaDato("Faltan el monto del préstamo o la tasa anual. Pídelos al usuario.")
    encabezado = {
        "monto": dinero(Decimal(str(monto))),
        "tasa_anual": tasa_en_texto(Decimal(str(tasa))),
        "plazo": f"{PLAZO_MESES} meses",
    }
    if solicitud is not None and (monto, tasa) != (solicitud.monto, solicitud.tasa):
        encabezado["nota"] = "Es una simulación con valores distintos a los de la solicitud"
    elif solicitud is not None and solicitud.decision == "Rechazar":
        encabezado["nota"] = "Es una simulación: la solicitud no fue aprobada"
    return monto, tasa, encabezado


def _estado_solicitud(_: _SinDatos, c: Contexto) -> dict[str, Any]:
    s = c.solicitud
    hay_pendientes = any(r.estado != "completo" for r in s.requisitos)
    estado = {
        "decision": ESTADOS_SOLICITUD[s.decision],
        "banda": s.banda,
        "mensaje": mensaje_de_estado(s.decision, hay_pendientes),
    }
    if c.rechazada:
        fecha = en_colombia(s.fecha) + timedelta(days=DIAS_PARA_VOLVER)
        estado["puede_volver_a_solicitar_desde"] = f"{fecha:%d/%m/%Y}"
    return estado


def _requisitos_pendientes(_: _SinDatos, c: Contexto) -> dict[str, Any]:
    requisitos = [{"nombre": r.nombre, "estado": _ESTADOS[r.estado]} for r in c.solicitud.requisitos]
    pendientes = [r for r in requisitos if r["estado"] != "completo"]
    return {
        "mensaje": mensaje_de_estado(c.solicitud.decision, bool(pendientes)),
        "faltan": pendientes,
        "completos": [r["nombre"] for r in requisitos if r["estado"] == "completo"],
    }


def _plan_de_pagos(datos: _Credito, c: Contexto) -> dict[str, Any]:
    monto, tasa, encabezado = _credito(datos, c.solicitud)
    plan = calcular_plan(monto, tasa, PLAZO_MESES)
    return {
        **encabezado,
        "cuota_mensual": dinero(plan.cuota),
        "total_intereses": dinero(plan.total_intereses),
        "total_a_pagar": dinero(plan.total_pagado),
        "columnas": ["cuota", "pago", "interés", "abono a capital", "saldo"],
        "cuotas": [
            [q.numero, dinero(q.pago), dinero(q.interes), dinero(q.abono_capital), dinero(q.saldo)] for q in plan.cuotas
        ],
    }


def _simular_abono(datos: _Abono, c: Contexto) -> dict[str, Any]:
    monto, tasa, encabezado = _credito(datos, c.solicitud)
    original = calcular_plan(monto, tasa, PLAZO_MESES)
    nuevo = calcular_plan(monto, tasa, PLAZO_MESES, datos.abono, datos.cuota_numero)
    return {
        **encabezado,
        "abono_aplicado": dinero(sum((q.abono_extra for q in nuevo.cuotas), Decimal(0))),
        "en_la_cuota": datos.cuota_numero,
        "cuota_mensual": dinero(nuevo.cuota),
        "ultima_cuota_sin_abono": PLAZO_MESES,
        "ultima_cuota_con_abono": nuevo.cuotas[-1].numero,
        "intereses_sin_abono": dinero(original.total_intereses),
        "intereses_con_abono": dinero(nuevo.total_intereses),
        "ahorro_en_intereses": dinero(original.total_intereses - nuevo.total_intereses),
        "total_a_pagar_con_abono": dinero(nuevo.total_pagado),
    }


def _porcentaje(proporcion: float) -> str:
    return tasa_en_texto(Decimal(str(round(proporcion * 100, 2))))


def _consultar_politica(_: _SinDatos, c: Contexto) -> dict[str, Any]:
    politica = c.servicio.politica
    limites = [0.0, *politica["bandas"]["cortes_pd"], 1.0]
    margen = _porcentaje(politica["margen_revision"])
    resultado = {
        "como_se_decide": (
            "Se estima la probabilidad de impago (PD) y con ella la ganancia esperada por peso prestado, que descuenta "
            f"un costo operativo de {_porcentaje(politica['costo_operativo'])}."
        ),
        "decisiones": {
            "Aprobar": f"la ganancia esperada es de +{margen} o más",
            "Revisar": f"la ganancia esperada está entre −{margen} y +{margen}: la cierra un analista",
            "Rechazar": f"la ganancia esperada es de −{margen} o menos",
        },
        "bandas_segun_pd": {
            nombre: f"más de {_porcentaje(a)} y hasta {_porcentaje(b)}" if a else f"hasta {_porcentaje(b)}"
            for nombre, a, b in zip(politica["bandas"]["nombres"], limites, limites[1:])
        },
        "significado_de_las_bandas": "La A es la de menor probabilidad de impago y la E la de mayor",
        "si_se_rechaza": MENSAJES["Rechazar"],
    }
    if not c.rechazada:  # en un rechazo no se habla de requisitos
        resultado["requisitos_por_decision"] = {d: [nombre for nombre, _ in lista] for d, lista in REQUISITOS.items()}
        resultado["los_requisitos_cambian_la_decision"] = False
    return resultado


_FUNCIONES = {
    "estado_solicitud": (_SinDatos, _estado_solicitud),
    "requisitos_pendientes": (_SinDatos, _requisitos_pendientes),
    "plan_de_pagos": (_Credito, _plan_de_pagos),
    "simular_abono": (_Abono, _simular_abono),
    "consultar_politica": (_SinDatos, _consultar_politica),
}
_DE_LA_SOLICITUD = {"estado_solicitud", "requisitos_pendientes"}


def _disponible(nombre: str, decision: str | None) -> bool:
    """Sin solicitud no se puede consultar ninguna, y una rechazada no tiene requisitos."""
    if decision is None:
        return nombre not in _DE_LA_SOLICITUD
    return decision != "Rechazar" or nombre != "requisitos_pendientes"


_MONTO_Y_TASA = {
    "monto": {"type": "number", "description": "Monto del préstamo en dólares, por ejemplo 12000"},
    "tasa": {"type": "number", "description": "Tasa de interés anual en porcentaje, por ejemplo 11.5"},
}


def _definicion(nombre: str, descripcion: str, propiedades: dict[str, Any], obligatorios: list[str]) -> dict[str, Any]:
    parametros = {"type": "object", "properties": propiedades, "required": obligatorios, "additionalProperties": False}
    return {"type": "function", "function": {"name": nombre, "description": descripcion, "parameters": parametros}}


def definiciones(decision: str | None) -> list[dict[str, Any]]:
    """Herramientas según la decisión de la solicitud vinculada; None si no hay ninguna."""
    con_solicitud = decision is not None
    credito = [] if con_solicitud else ["monto", "tasa"]
    origen = " Sin monto ni tasa usa los de la solicitud." if con_solicitud else ""
    requisitos = "" if decision == "Rechazar" else ", con los requisitos por decisión"
    abono = {
        "abono": {"type": "number", "description": "Valor del abono extra en dólares"},
        "cuota_numero": {"type": "integer", "description": "Número de la cuota (1 a 36) en que se hace el abono"},
    }
    todas = [
        _definicion("estado_solicitud", "Decisión, banda de riesgo y mensaje de la solicitud.", {}, []),
        _definicion("requisitos_pendientes", "Requisitos que faltan y los ya completos, con su estado actual.", {}, []),
        _definicion(
            "plan_de_pagos",
            f"Cuota mensual, intereses, total y las 36 cuotas de un préstamo.{origen}",
            _MONTO_Y_TASA,
            credito,
        ),
        _definicion(
            "simular_abono",
            "Efecto de un abono extra único a capital: la cuota se mantiene y el plazo se acorta. Devuelve la cuota en "
            f"que terminaría y el ahorro en intereses.{origen}",
            {**_MONTO_Y_TASA, **abono},
            [*credito, *abono],
        ),
        _definicion(
            "consultar_politica",
            f"Política de crédito en general: cómo se decide, zona de revisión y bandas{requisitos}.",
            {},
            [],
        ),
    ]
    return [h for h in todas if _disponible(h["function"]["name"], decision)]


def ejecutar(nombre: str, argumentos: str, contexto: Contexto) -> str:
    """Ejecuta una herramienta. Los errores vuelven como texto para que el modelo los corrija o los explique."""
    decision = contexto.solicitud.decision if contexto.solicitud else None
    if nombre not in _FUNCIONES or not _disponible(nombre, decision):
        resultado = {"error": "Esa herramienta no está disponible en esta conversación."}
    else:
        esquema, funcion = _FUNCIONES[nombre]
        try:
            resultado = funcion(esquema.model_validate_json(argumentos or "{}"), contexto)
        except ValidationError as e:
            campos = ", ".join(sorted({str(error["loc"][0]) for error in e.errors() if error["loc"]}))
            resultado = {
                "error": f"Datos no válidos: {campos or 'formato'}. El monto y el abono van de 0,01 a 10.000.000, la "
                "tasa es mayor que 0 y hasta 100, y la cuota va de 1 a 36."
            }
        except _FaltaDato as e:
            resultado = {"error": str(e)}
    return json.dumps(resultado, ensure_ascii=False)
