"""Metadatos del formulario y casos de ejemplo."""
from typing import Any

from fastapi import APIRouter

from app.dependencias import Servicio
from app.servicios.formulario import obtener_campos, obtener_opciones

router = APIRouter(tags=["formulario"])


@router.get("/formulario")
def formulario() -> dict[str, Any]:
    return {"campos": obtener_campos(), "opciones": obtener_opciones()}


@router.get("/casos-ejemplo")
def casos_ejemplo(servicio: Servicio) -> list[dict[str, Any]]:
    """Solo las entradas (nunca el resultado esperado), con la forma que recibe POST /evaluar."""
    casos = []
    for n, caso in enumerate(servicio.casos_control, start=1):
        datos = dict(caso["entrada"])
        datos.pop("installment")  # la cuota se calcula con el monto y la tasa
        casos.append(
            {
                "id": caso["id"],
                "cliente": {  # ficticio: los casos de control no traen datos personales
                    "identificacion": f"PRUEBA{n:02}",
                    "nombre": f"Cliente de prueba {n:02}",
                    "autorizacion_datos": True,
                },
                "monto": datos.pop("loan_amnt"),
                "tasa": datos.pop("int_rate"),
                "datos": datos,
            }
        )
    return casos
