"""Metadatos del formulario y casos de ejemplo."""
from typing import Any

from fastapi import APIRouter

from app.dependencias import Servicio
from app.servicios.formulario import casos_de_ejemplo, obtener_campos, obtener_opciones

router = APIRouter(tags=["formulario"])


@router.get("/formulario")
def formulario() -> dict[str, Any]:
    return {"campos": obtener_campos(), "opciones": obtener_opciones()}


@router.get("/casos-ejemplo")
def casos_ejemplo(servicio: Servicio) -> list[dict[str, Any]]:
    return casos_de_ejemplo(servicio)
