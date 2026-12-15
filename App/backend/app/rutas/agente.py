"""Chat con ÁNGEL."""
import json
import logging
from collections.abc import Iterator
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from app.dependencias import Servicio, Sesion
from app.esquemas import FechaUTC, SolicitudEvaluada
from app.rutas.solicitudes import solicitud_completa
from app.seguridad import SesionActiva, verificar_con_limite
from app.servicios.angel.charla import (
    Charla,
    buscar_con_identificacion,
    nueva_charla,
    registrar_pregunta,
    responder,
    retomar_charla,
    ultima_charla,
)
from app.servicios.angel.configuracion import clave_openrouter, leer_configuracion
from app.servicios.angel.proveedor import SIN_CONEXION, SIN_SERVICIO, ErrorAngel
from app.servicios.historial import MAXIMO_ID
from app.servicios.modelo import ServicioModelo
from app.tablas import MensajeAgente, SesionAcceso, Solicitud

router = APIRouter(prefix="/agente", tags=["agente"])
registro = logging.getLogger("uvicorn.error.angel")


class AccesoSolicitud(BaseModel):
    """La identificación viaja en el cuerpo, nunca en la dirección."""

    model_config = ConfigDict(extra="forbid")

    solicitud_id: Annotated[int, Field(ge=1, le=MAXIMO_ID)]
    identificacion: str | None = None


class PeticionAgente(BaseModel):
    """Con `conversacion_id` continúa una conversación; sin él empieza otra, vinculada o no a una solicitud."""

    model_config = ConfigDict(extra="forbid")

    mensaje: str
    conversacion_id: UUID | None = None
    solicitud: AccesoSolicitud | None = None


class Ajustes(BaseModel):
    disponible: bool
    max_caracteres: int


class Mensaje(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    rol: Literal["usuario", "angel"]
    contenido: str
    fecha: FechaUTC


class ConversacionAbierta(BaseModel):
    solicitud: SolicitudEvaluada
    conversacion_id: UUID | None
    mensajes: list[Mensaje]


@router.get("")
def ajustes() -> Ajustes:
    return Ajustes(disponible=clave_openrouter() is not None, max_caracteres=leer_configuracion().max_caracteres)


def _abrir(datos: AccesoSolicitud, sesion: Session, request: Request, acceso: SesionAcceso | None) -> Solicitud:
    def buscar() -> Solicitud | None:
        return buscar_con_identificacion(sesion, datos.solicitud_id, datos.identificacion, acceso is not None)

    solicitud = verificar_con_limite(sesion, "solicitud", request, buscar)
    if solicitud is None:
        raise HTTPException(404, "No encontramos una solicitud con ese número y esa identificación.")
    return solicitud


@router.post("/solicitud")
def abrir(
    datos: AccesoSolicitud, sesion: Sesion, servicio: Servicio, request: Request, acceso: SesionActiva
) -> ConversacionAbierta:
    """Solicitud para el encabezado del chat y su última conversación."""
    solicitud = _abrir(datos, sesion, request, acceso)
    charla = ultima_charla(sesion, solicitud)
    return ConversacionAbierta(
        solicitud=SolicitudEvaluada.model_validate(solicitud_completa(solicitud, servicio)),
        conversacion_id=charla.id if charla else None,
        mensajes=[Mensaje.model_validate(m) for m in charla.mensajes] if charla else [],
    )


def _evento(nombre: str, datos: dict[str, Any]) -> str:
    return f"event: {nombre}\ndata: {json.dumps(datos, ensure_ascii=False)}\n\n"


def _eventos(sesion: Session, charla: Charla, pregunta: MensajeAgente, servicio: ServicioModelo) -> Iterator[str]:
    try:
        for parte in responder(sesion, charla, pregunta, servicio):
            yield _evento("texto", {"texto": parte})
    except ErrorAngel as e:
        yield _evento("error", {"mensaje": str(e)})
    except Exception:
        # La respuesta ya empezó: el error solo puede avisarse como un evento más
        registro.exception("ÁNGEL falló al responder")
        yield _evento("error", {"mensaje": SIN_CONEXION})
    else:
        # Hasta aquí la conversación puede no existir: una pregunta que falla no se guarda
        yield _evento("fin", {"conversacion_id": charla.id})


@router.post("", response_class=StreamingResponse)
def conversar(
    peticion: PeticionAgente, sesion: Sesion, servicio: Servicio, request: Request, acceso: SesionActiva
) -> StreamingResponse:
    """Responde con eventos SSE: varios `texto` y, al final, `fin` o `error`."""
    if clave_openrouter() is None:
        raise HTTPException(503, SIN_SERVICIO)
    if peticion.conversacion_id:
        charla = retomar_charla(sesion, str(peticion.conversacion_id))
    elif peticion.solicitud:
        charla = nueva_charla(_abrir(peticion.solicitud, sesion, request, acceso))
    else:
        charla = nueva_charla(None)
    pregunta = registrar_pregunta(sesion, charla, peticion.mensaje)
    return StreamingResponse(
        _eventos(sesion, charla, pregunta, servicio),
        media_type="text/event-stream",
        headers={"X-Accel-Buffering": "no"},
    )
