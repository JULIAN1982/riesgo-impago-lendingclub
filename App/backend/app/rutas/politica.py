"""Datos generales de la política para los textos de la interfaz.

No expone G, L, límites por grado ni pesos de variables (CLAUDE.md, sección 8).
"""
from fastapi import APIRouter
from pydantic import BaseModel

from app.dependencias import Servicio
from app.servicios.modelo import Modo

router = APIRouter(tags=["politica"])


class BandaPD(BaseModel):
    nombre: str
    pd_min: float  # excluido, salvo en la primera banda
    pd_max: float  # incluido


class RespuestaPolitica(BaseModel):
    bandas: list[BandaPD]
    margen_revision: float
    costo_operativo: float
    pd_media: dict[Modo, float]


@router.get("/politica")
def politica(servicio: Servicio) -> RespuestaPolitica:
    bandas = servicio.politica["bandas"]
    limites = [0.0, *bandas["cortes_pd"], 1.0]
    return RespuestaPolitica(
        bandas=[
            BandaPD(nombre=n, pd_min=a, pd_max=b) for n, a, b in zip(bandas["nombres"], limites, limites[1:])
        ],
        margen_revision=servicio.politica["margen_revision"],
        costo_operativo=servicio.politica["costo_operativo"],
        pd_media={modo: servicio.pd_media_prueba(modo) for modo in Modo},
    )
