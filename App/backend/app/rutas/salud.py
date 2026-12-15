"""Estado de la aplicación."""
from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter(tags=["salud"])


class RespuestaSalud(BaseModel):
    estado: str
    version_modelo: dict[str, str]  # una versión por modo


@router.get("/salud", response_model=RespuestaSalud)
def salud(request: Request) -> RespuestaSalud:
    """Estado de la app y versión del modelo (desde el manifiesto)."""
    servicio = request.app.state.servicio_modelo
    return RespuestaSalud(
        estado="ok",
        version_modelo={modo.value: servicio.version(modo) for modo in servicio.pipelines},
    )
