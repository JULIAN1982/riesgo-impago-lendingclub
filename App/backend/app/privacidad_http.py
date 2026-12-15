"""Para que los datos personales no queden en los registros del servidor ni en la memoria del navegador."""
import logging

from starlette.types import ASGIApp, Message, Receive, Scope, Send


class SinParametros(logging.Filter):
    """uvicorn registra la dirección completa de cada petición; aquí se le quita lo que va después de «?»."""

    def filter(self, registro: logging.LogRecord) -> bool:
        if isinstance(registro.args, tuple):
            registro.args = tuple(
                a.split("?", 1)[0] if isinstance(a, str) and a.startswith("/") else a for a in registro.args
            )
        return True


def limpiar_registros() -> None:
    registro = logging.getLogger("uvicorn.access")
    if not any(isinstance(f, SinParametros) for f in registro.filters):
        registro.addFilter(SinParametros())


class SinCopia:
    """Cache-Control: no-store en toda la API: al salir, el navegador no conserva las respuestas."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        async def enviar(mensaje: Message) -> None:
            if mensaje["type"] == "http.response.start":
                otros = [(k, v) for k, v in mensaje["headers"] if k.lower() != b"cache-control"]
                mensaje["headers"] = [*otros, (b"cache-control", b"no-store")]
            await send(mensaje)

        es_api = scope["type"] == "http" and scope["path"].startswith("/api")
        await self.app(scope, receive, enviar if es_api else send)
