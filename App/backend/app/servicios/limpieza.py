"""Limpieza diaria de la demostración (CLAUDE.md, sección 8).

El servicio gratuito se duerme, así que no hay una tarea a hora fija: la primera petición de cada día (hora de
Colombia) borra lo que agregaron los visitantes, antes de responder, y deja los 20 casos de ejemplo como al inicio.
"""
import os
from datetime import date

from fastapi import Depends, HTTPException, Request
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.dependencias import Servicio, Sesion
from app.esquemas import PeticionEvaluar
from app.seguridad import modo_demo
from app.servicios.documentos.contenido import en_colombia
from app.servicios.formulario import casos_de_ejemplo
from app.servicios.modelo import Modo, ServicioModelo
from app.servicios.requisitos import REQUISITOS
from app.servicios.solicitudes import crear_solicitud
from app.tablas import ControlLimpieza, MensajeAgente, RequisitoSolicitud, Solicitud, ahora_utc

MODO_EJEMPLOS = Modo.CLIENTE_LC
BASE_CON_DATOS = (
    "LIMPIEZA_DIARIA está encendida en una base que ya tenía solicitudes. "
    "Para no borrarlas, usa una base vacía o apaga LIMPIEZA_DIARIA."
)


def limpieza_activa() -> bool:
    """Solo con "true" y en modo demostración: con claves, las solicitudes nunca se borran."""
    return modo_demo() and os.environ.get("LIMPIEZA_DIARIA", "").strip().lower() == "true"


def _restaurar(sesion: Session, casos: list[int]) -> None:
    ahora = ahora_utc()
    for solicitud in sesion.scalars(select(Solicitud).where(Solicitud.id.in_(casos))):
        # Con la fecha del día, los 90 días para volver a solicitar no quedan en el pasado
        solicitud.fecha = solicitud.fecha_autorizacion = ahora
        iniciales = dict(REQUISITOS[solicitud.decision])
        for requisito in solicitud.requisitos:
            requisito.estado = iniciales[requisito.nombre]


def _crear(sesion: Session, servicio: ServicioModelo) -> list[int]:
    solicitudes = []
    for caso in casos_de_ejemplo(servicio):
        del caso["id"]
        solicitudes.append(crear_solicitud(PeticionEvaluar(modo=MODO_EJEMPLOS, **caso), servicio))
    sesion.add_all(solicitudes)
    sesion.flush()
    return [s.id for s in solicitudes]


def limpiar(sesion: Session, servicio: ServicioModelo, hoy: date) -> None:
    """Todo o nada: si algo falla, no se borra nada y lo intenta la petición siguiente."""
    # La fila queda bloqueada hasta el final: si llegan varias peticiones a la vez, solo limpia una
    control = sesion.get_one(ControlLimpieza, 1, with_for_update=True)
    if control.dia is not None and control.dia >= hoy:
        sesion.rollback()
        return
    if control.dia is None and sesion.scalar(select(Solicitud.id).limit(1)) is not None:
        sesion.rollback()
        raise HTTPException(503, BASE_CON_DATOS)

    versiones = set(sesion.scalars(select(Solicitud.version_modelo).where(Solicitud.id.in_(control.casos))))
    # Con otra versión del modelo los casos se evalúan de nuevo: la vista del analista no explica versiones anteriores
    casos = control.casos if versiones == {servicio.version(MODO_EJEMPLOS)} else []
    sesion.execute(delete(MensajeAgente))
    sesion.execute(delete(RequisitoSolicitud).where(RequisitoSolicitud.solicitud_id.not_in(casos)))
    sesion.execute(delete(Solicitud).where(Solicitud.id.not_in(casos)))
    if casos:
        _restaurar(sesion, casos)
    else:
        control.casos = _crear(sesion, servicio)
    control.dia = hoy
    sesion.commit()


def _limpiar_si_cambio_el_dia(request: Request, sesion: Sesion, servicio: Servicio) -> None:
    if not limpieza_activa():
        return
    hoy = en_colombia(ahora_utc()).date()
    if request.app.state.dia_limpio != hoy:  # evita consultar la base en cada petición
        limpiar(sesion, servicio, hoy)
        request.app.state.dia_limpio = hoy


ConLimpieza = Depends(_limpiar_si_cambio_el_dia)
