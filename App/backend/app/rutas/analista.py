"""Vista interna del analista. Todas las rutas exigen entrar como analista."""
from fastapi import APIRouter, HTTPException

from app.dependencias import Servicio, Sesion
from app.esquemas import ContribucionShap, ExplicacionShap
from app.seguridad import SoloAnalista
from app.servicios.explicacion import explicar
from app.servicios.modelo import Modo
from app.tablas import Solicitud

router = APIRouter(prefix="/analista", tags=["analista"], dependencies=[SoloAnalista])


@router.get("/solicitudes/{solicitud_id}/explicacion")
def explicacion(solicitud_id: int, sesion: Sesion, servicio: Servicio) -> ExplicacionShap:
    """Contribuciones SHAP por concepto, de mayor a menor efecto (logit calibrado)."""
    solicitud = sesion.get(Solicitud, solicitud_id)
    if solicitud is None:
        raise HTTPException(404, "La solicitud no existe")
    modo = Modo(solicitud.modo)
    actual = servicio.version(modo)
    if solicitud.version_modelo != actual:
        raise HTTPException(
            409,
            f"La solicitud se evaluó con otra versión del modelo ({solicitud.version_modelo}) "
            f"y no se puede explicar con la actual ({actual})",
        )
    resultado = explicar(modo, solicitud.entrada, servicio)
    return ExplicacionShap(
        solicitud_id=solicitud.id,
        modo=modo,
        version_modelo=actual,
        pd=solicitud.pd,
        escala="logit calibrado",
        base=resultado.base,
        contribuciones=[ContribucionShap.model_validate(c) for c in resultado.contribuciones],
    )
