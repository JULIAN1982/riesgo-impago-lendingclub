"""Entrega la interfaz compilada (frontend/dist) desde el mismo servicio que la API.

Así comparten dirección, que es lo que necesita la cookie de la sesión. En desarrollo la entrega Vite.
"""
from pathlib import Path, PurePosixPath

from fastapi import FastAPI
from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

DIR_INTERFAZ = Path(__file__).resolve().parents[2] / "frontend" / "dist"


class _Interfaz(StaticFiles):
    async def get_response(self, path: str, scope: Scope) -> Response:
        ruta = PurePosixPath(scope["path"])
        if ruta.parts[1:2] == ("api",):
            raise HTTPException(404)
        try:
            respuesta = await super().get_response(path, scope)
        except HTTPException as e:
            # /historial o /analista/... no son archivos: los resuelve React en el navegador
            if e.status_code != 404 or ruta.suffix:
                raise
            respuesta = await super().get_response("index.html", scope)
        # Los de assets/ cambian de nombre en cada versión; los demás se revisan siempre
        en_assets = ruta.parts[1:2] == ("assets",)
        respuesta.headers["cache-control"] = "public, max-age=31536000, immutable" if en_assets else "no-cache"
        return respuesta


def montar_interfaz(app: FastAPI, carpeta: Path = DIR_INTERFAZ) -> None:
    """Va después de las rutas de la API. Sin interfaz compilada no hace nada."""
    if (carpeta / "index.html").is_file():
        app.mount("/", _Interfaz(directory=carpeta, html=True), name="interfaz")
