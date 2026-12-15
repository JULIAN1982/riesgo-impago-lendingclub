"""Ajustes de ÁNGEL. Todos salen de variables de entorno (ver .env.example)."""
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Configuracion:
    modelo: str
    max_tokens: int  # por respuesta, contando el razonamiento del modelo
    temperatura: float | None  # vacía: no se envía
    max_caracteres: int  # por mensaje
    max_preguntas: int  # por conversación
    max_diario: int  # preguntas al día en toda la app


def _entero(variable: str, por_defecto: int) -> int:
    return int(os.environ.get(variable) or por_defecto)


def leer_configuracion() -> Configuracion:
    return Configuracion(
        modelo=os.environ.get("LLM_MODEL") or "anthropic/claude-haiku-5.5",
        max_tokens=_entero("LLM_MAX_TOKENS", 8000),
        temperatura=float(os.environ["LLM_TEMPERATURE"]) if os.environ.get("LLM_TEMPERATURE") else None,
        max_caracteres=_entero("ANGEL_MAX_CARACTERES", 500),
        max_preguntas=_entero("ANGEL_MAX_PREGUNTAS", 30),
        max_diario=_entero("ANGEL_MAX_DIARIO", 200),
    )


def clave_openrouter() -> str | None:
    return os.environ.get("OPENROUTER_API_KEY") or None
