"""Descarga del documento del crédito."""
from fastapi import APIRouter, Response

from app.dependencias import Sesion
from app.rutas.solicitudes import buscar_solicitud
from app.servicios.documentos.contenido import crear_contenido
from app.servicios.documentos.excel import crear_excel
from app.servicios.documentos.pdf import crear_pdf

router = APIRouter(prefix="/solicitudes/{solicitud_id}", tags=["documentos"])

TIPO_EXCEL = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _descarga(contenido: bytes, tipo: str, solicitud_id: int, extension: str) -> Response:
    # El nombre del archivo no lleva datos del cliente
    nombre = f"plan_de_pagos_solicitud_{solicitud_id}.{extension}"
    return Response(contenido, media_type=tipo, headers={"Content-Disposition": f'attachment; filename="{nombre}"'})


@router.get("/documento.pdf", response_class=Response)
def documento_pdf(solicitud_id: int, sesion: Sesion) -> Response:
    contenido = crear_contenido(buscar_solicitud(sesion, solicitud_id))
    return _descarga(crear_pdf(contenido), "application/pdf", solicitud_id, "pdf")


@router.get("/documento.xlsx", response_class=Response)
def documento_excel(solicitud_id: int, sesion: Sesion) -> Response:
    contenido = crear_contenido(buscar_solicitud(sesion, solicitud_id))
    return _descarga(crear_excel(contenido), TIPO_EXCEL, solicitud_id, "xlsx")
