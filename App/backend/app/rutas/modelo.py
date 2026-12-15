"""Datos para «Acerca del modelo». Es pública: no expone G, L ni pesos de variables (CLAUDE.md, sección 8)."""
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app.dependencias import Servicio
from app.servicios.evaluacion_prueba import obtener_evaluacion_prueba
from app.servicios.modelo import Modo

router = APIRouter(tags=["modelo"])

NombreConjunto = Literal["entrenamiento", "validacion", "prueba"]
Intervalo = tuple[float, float]


class Conjunto(BaseModel):
    nombre: NombreConjunto
    desde: str  # AAAA-MM
    hasta: str
    prestamos: int


class Metricas(BaseModel):
    auc: float
    gini: float
    ks: float
    brier: float
    ece: float
    pd_media: float
    impago_real: float


class ModeloEvaluado(BaseModel):
    modo: Modo
    version: str
    conjunto: NombreConjunto  # dónde se midió
    metricas: Metricas
    ic95: dict[str, Intervalo] | None


class BandaEvaluada(BaseModel):
    nombre: str
    prestamos: int
    pd_media: float
    impago_real: float


class Mejora(BaseModel):
    valor: float
    ic95: Intervalo


class RespuestaModelo(BaseModel):
    fecha_evaluacion: str
    repeticiones_bootstrap: int
    conjuntos: list[Conjunto]
    modelos: list[ModeloEvaluado]
    bandas: list[BandaEvaluada]
    decisiones: dict[str, float]
    mejora_revisiones_aprobadas: Mejora
    mejora_revisiones_rechazadas: Mejora
    versiones: dict[str, str]


@router.get("/modelo")
def modelo(servicio: Servicio) -> RespuestaModelo:
    e = obtener_evaluacion_prueba()
    validacion = servicio.manifiesto["modos"]["sin_subgrado"]["metricas_validacion_oof"]
    return RespuestaModelo(
        fecha_evaluacion=e["fecha"].split()[0],
        repeticiones_bootstrap=e["repeticiones_bootstrap"],
        conjuntos=e["conjuntos"],
        modelos=[
            ModeloEvaluado(
                modo=Modo.CLIENTE_LC,
                version=servicio.version(Modo.CLIENTE_LC),
                conjunto="prueba",
                metricas=e["metricas"],
                ic95=e["ic95"],
            ),
            ModeloEvaluado(
                modo=Modo.SOLICITUD_NUEVA,
                version=servicio.version(Modo.SOLICITUD_NUEVA),
                conjunto="validacion",  # no se evaluó en prueba
                metricas={n.lower().replace(" ", "_"): v for n, v in validacion.items()},
                ic95=None,
            ),
        ],
        bandas=e["bandas"],
        decisiones=e["decisiones"],
        mejora_revisiones_aprobadas=e["mejora_revisiones_aprobadas"],
        mejora_revisiones_rechazadas=e["mejora_revisiones_rechazadas"],
        versiones={"python": servicio.manifiesto["python"], **servicio.manifiesto["versiones"]},
    )
