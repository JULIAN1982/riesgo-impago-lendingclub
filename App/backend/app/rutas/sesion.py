"""Entrar y salir de la aplicación."""
from typing import Annotated

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.dependencias import Sesion
from app.esquemas import FechaUTC
from app.seguridad import (
    COOKIE,
    DURACION,
    Rol,
    SesionActiva,
    cerrar_sesion,
    iniciar_sesion,
    iniciar_sesion_demo,
    modo_demo,
)

router = APIRouter(prefix="/sesion", tags=["sesion"])


class PeticionSesion(BaseModel):
    """La clave o, solo en modo demostración, el rol."""

    model_config = ConfigDict(extra="forbid")

    clave: Annotated[str, Field(max_length=200)] | None = None
    rol: Rol | None = None

    @model_validator(mode="after")
    def _uno_de_los_dos(self):
        if (self.clave is None) == (self.rol is None):
            raise ValueError("Envía la clave o el rol")
        return self


class EstadoSesion(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    rol: Rol | None = None
    expira: FechaUTC | None = None
    demo: bool = Field(default_factory=modo_demo)


def _opciones_cookie(request: Request) -> dict:
    # Detrás del proxy de Render la petición llega por http, con el esquema original en el encabezado
    segura = "https" in (request.url.scheme, request.headers.get("x-forwarded-proto"))
    return {"httponly": True, "samesite": "strict", "secure": segura, "path": "/api"}


@router.get("")
def estado(acceso: SesionActiva) -> EstadoSesion:
    return EstadoSesion.model_validate(acceso) if acceso else EstadoSesion()


@router.post("")
def entrar(peticion: PeticionSesion, request: Request, response: Response, sesion: Sesion) -> EstadoSesion:
    """La clave escrita decide el rol. En modo demostración, el rol se elige."""
    if peticion.rol is not None:
        token, acceso = iniciar_sesion_demo(sesion, peticion.rol)
    else:
        token, acceso = iniciar_sesion(sesion, peticion.clave, request)
    response.set_cookie(COOKIE, token, max_age=int(DURACION.total_seconds()), **_opciones_cookie(request))
    return EstadoSesion.model_validate(acceso)


@router.delete("", status_code=204)
def salir(request: Request, response: Response, sesion: Sesion, acceso: SesionActiva) -> None:
    cerrar_sesion(sesion, acceso)
    response.delete_cookie(COOKIE, **_opciones_cookie(request))
