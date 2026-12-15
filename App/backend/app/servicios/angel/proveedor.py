"""Conexión con Claude a través de OpenRouter (API compatible con OpenAI)."""
import logging
from collections.abc import Generator
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

import openai

from app.servicios.angel.configuracion import clave_openrouter, leer_configuracion

URL = "https://openrouter.ai/api/v1"
registro = logging.getLogger("uvicorn.error.angel")

SIN_SERVICIO = "ÁNGEL no está disponible en este momento. Intenta de nuevo más tarde; el resto de la aplicación funciona."
OCUPADO = "ÁNGEL está atendiendo muchas preguntas. Espera un momento e intenta de nuevo."
SIN_CONEXION = "Se perdió la conexión con ÁNGEL. Intenta de nuevo en un momento."


class ErrorAngel(Exception):
    """Con un mensaje en español para el usuario. La causa técnica queda en el registro del servidor."""


@dataclass
class Turno:
    """Lo que respondió el modelo en una petición."""

    texto: str = ""
    llamadas: list[dict[str, Any]] = field(default_factory=list)
    razonamiento: list[dict[str, Any]] = field(default_factory=list)
    fin: str | None = None
    costo: float = 0.0  # en dólares, el que informa OpenRouter

    def como_mensaje(self) -> dict[str, Any]:
        mensaje = {"role": "assistant", "content": self.texto or None, "tool_calls": self.llamadas}
        # Al usar herramientas, el razonamiento se devuelve sin cambios para que el modelo lo continúe
        return {**mensaje, "reasoning_details": self.razonamiento} if self.razonamiento else mensaje


@lru_cache(maxsize=1)
def _cliente(clave: str) -> openai.OpenAI:
    return openai.OpenAI(api_key=clave, base_url=URL, timeout=60, max_retries=1)


def obtener_cliente() -> openai.OpenAI:
    clave = clave_openrouter()
    if clave is None:
        raise ErrorAngel(SIN_SERVICIO)
    return _cliente(clave)


def _unir_razonamiento(partes: list[dict[str, Any]], nuevas: list[dict[str, Any]]) -> None:
    """Los fragmentos de un mismo bloque llegan con el mismo índice."""
    for nueva in nuevas:
        bloque = next((p for p in partes if p.get("index") == nueva.get("index") and p["type"] == nueva["type"]), None)
        if bloque is None:
            partes.append(dict(nueva))
            continue
        for clave, valor in nueva.items():
            if clave in ("text", "summary", "data") and valor:
                bloque[clave] = (bloque.get(clave) or "") + valor
            elif valor is not None:
                bloque[clave] = valor


def _unir_llamadas(llamadas: dict[int, dict[str, Any]], nuevas: list[Any]) -> None:
    """El nombre llega primero y los argumentos por partes."""
    for nueva in nuevas:
        vacia = {"id": "", "type": "function", "function": {"name": "", "arguments": ""}}
        llamada = llamadas.setdefault(nueva.index, vacia)
        llamada["id"] = nueva.id or llamada["id"]
        if nueva.function:
            llamada["function"]["name"] += nueva.function.name or ""
            llamada["function"]["arguments"] += nueva.function.arguments or ""


def _traducir(error: openai.OpenAIError) -> ErrorAngel:
    cuerpo = getattr(error, "body", None)
    codigo = getattr(error, "status_code", None) or (cuerpo.get("code") if isinstance(cuerpo, dict) else None)
    registro.error("OpenRouter falló: %s, código %s", type(error).__name__, codigo)
    if codigo == 429:
        return ErrorAngel(OCUPADO)
    # 401 clave no válida, 402 sin saldo, 403 límite de la clave, 400 o 404 petición o modelo mal configurados
    if codigo in (400, 401, 402, 403, 404):
        return ErrorAngel(SIN_SERVICIO)
    return ErrorAngel(SIN_CONEXION)


def transmitir(
    mensajes: list[dict[str, Any]], herramientas: list[dict[str, Any]], puede_llamar: bool
) -> Generator[str, None, Turno]:
    """Entrega el texto a medida que llega y devuelve el turno completo."""
    configuracion = leer_configuracion()
    cliente = obtener_cliente()
    turno = Turno()
    llamadas: dict[int, dict[str, Any]] = {}
    try:
        with cliente.chat.completions.create(
            model=configuracion.modelo,
            max_tokens=configuracion.max_tokens,
            # Claude Haiku 5.5 no la admite y OpenRouter la descarta; se envía por si cambia el modelo
            temperature=openai.omit if configuracion.temperatura is None else configuracion.temperatura,
            messages=mensajes,
            tools=herramientas,
            tool_choice="auto" if puede_llamar else "none",
            stream=True,
            extra_body={
                "reasoning": {"effort": "low"},
                # Solo proveedores que no guardan los mensajes para entrenar
                "provider": {"data_collection": "deny"},
                "cache_control": {"type": "ephemeral"},
            },
        ) as fragmentos:
            for fragmento in fragmentos:
                if fragmento.usage:
                    turno.costo = getattr(fragmento.usage, "cost", None) or 0.0
                if not fragmento.choices:
                    continue
                opcion = fragmento.choices[0]
                turno.fin = opcion.finish_reason or turno.fin
                _unir_llamadas(llamadas, opcion.delta.tool_calls or [])
                _unir_razonamiento(turno.razonamiento, getattr(opcion.delta, "reasoning_details", None) or [])
                if opcion.delta.content:
                    turno.texto += opcion.delta.content
                    yield opcion.delta.content
    except openai.OpenAIError as e:
        raise _traducir(e) from e
    turno.llamadas = [llamadas[i] for i in sorted(llamadas)]
    registro.info("ÁNGEL: fin=%s, costo=US$%.6f", turno.fin, turno.costo)
    return turno
