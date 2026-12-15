"""Evaluación, detalle y requisitos de las solicitudes."""
from typing import Any

from fastapi import APIRouter, HTTPException
from sqlalchemy.orm import Session

from app.dependencias import Servicio, Sesion
from app.esquemas import (
    CambioRequisito,
    PeticionEvaluar,
    Requisito,
    SolicitudDetalle,
    SolicitudEvaluada,
)
from app.seguridad import SesionObligatoria, exigir_analista
from app.servicios.evaluacion import aviso_tasa, evaluar
from app.servicios.formulario import nombre_de_opcion
from app.servicios.modelo import Modo, ServicioModelo
from app.servicios.pagos import a_centavos
from app.servicios.requisitos import MENSAJES, REQUISITOS, REVISION_ANALISTA
from app.tablas import RequisitoSolicitud, Solicitud, ahora_utc

router = APIRouter(tags=["solicitudes"])


def datos_basicos(s: Solicitud) -> dict[str, Any]:
    columnas = {c.key: getattr(s, c.key) for c in Solicitud.__table__.columns}
    return {
        **columnas,
        "proposito": nombre_de_opcion("purpose", s.entrada.get("purpose")),
        "grado_deducido": s.modo == Modo.SOLICITUD_NUEVA.value,
    }


def solicitud_completa(s: Solicitud, servicio: ServicioModelo) -> dict[str, Any]:
    return {
        **datos_basicos(s),
        "mensaje": MENSAJES[s.decision],
        "aviso": aviso_tasa(Modo(s.modo), s.tasa, servicio),
        "requisitos": s.requisitos,
    }


def buscar_solicitud(sesion: Session, solicitud_id: int) -> Solicitud:
    solicitud = sesion.get(Solicitud, solicitud_id)
    if solicitud is None:
        raise HTTPException(404, "La solicitud no existe")
    return solicitud


@router.post("/evaluar")
def evaluar_solicitud(peticion: PeticionEvaluar, sesion: Sesion, servicio: Servicio) -> SolicitudEvaluada:
    e = evaluar(peticion.modo, peticion.datos.model_dump(), peticion.monto, peticion.tasa, servicio)
    solicitud = Solicitud(
        cliente_identificacion=peticion.cliente.identificacion,
        cliente_nombre=peticion.cliente.nombre,
        autorizacion_datos=peticion.cliente.autorizacion_datos,
        fecha_autorizacion=ahora_utc(),
        modo=peticion.modo.value,
        entrada=e.entrada,
        monto=peticion.monto,
        tasa=peticion.tasa,
        cuota=float(a_centavos(e.cuota)),
        pd=e.pd,
        banda=e.banda,
        grado=e.grado,
        decision=e.decision,
        ganancia_esperada=e.ganancia_esperada,
        version_modelo=servicio.version(peticion.modo),
        requisitos=[RequisitoSolicitud(nombre=n, estado=estado) for n, estado in REQUISITOS[e.decision]],
    )
    sesion.add(solicitud)
    sesion.commit()
    return SolicitudEvaluada.model_validate(solicitud_completa(solicitud, servicio))


@router.get("/solicitudes/{solicitud_id}")
def detalle(solicitud_id: int, sesion: Sesion, servicio: Servicio) -> SolicitudDetalle:
    return SolicitudDetalle.model_validate(solicitud_completa(buscar_solicitud(sesion, solicitud_id), servicio))


@router.patch("/solicitudes/{solicitud_id}/requisitos/{requisito_id}")
def cambiar_requisito(
    solicitud_id: int, requisito_id: int, cambio: CambioRequisito, sesion: Sesion, acceso: SesionObligatoria
) -> Requisito:
    """Cambia el estado de un requisito. No modifica la decisión de la solicitud.

    "Revisión del analista" exige entrar como analista.
    """
    solicitud = buscar_solicitud(sesion, solicitud_id)
    requisito = next((r for r in solicitud.requisitos if r.id == requisito_id), None)
    if requisito is None:
        raise HTTPException(404, "El requisito no existe en esta solicitud")
    if requisito.nombre == REVISION_ANALISTA:
        exigir_analista(acceso)
    requisito.estado = cambio.estado
    sesion.commit()
    return Requisito.model_validate(requisito)
