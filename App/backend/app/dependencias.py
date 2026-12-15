"""Dependencias compartidas por las rutas."""
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.base_datos import obtener_sesion
from app.servicios.modelo import ServicioModelo


def _servicio(request: Request) -> ServicioModelo:
    return request.app.state.servicio_modelo


Sesion = Annotated[Session, Depends(obtener_sesion)]
Servicio = Annotated[ServicioModelo, Depends(_servicio)]
