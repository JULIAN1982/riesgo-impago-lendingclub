"""Punto de entrada: uvicorn app.main:app (desde backend/)."""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from app.errores import errores_de_validacion
from app.interfaz import montar_interfaz
from app.privacidad_http import SinCopia, limpiar_registros
from app.rutas import (
    agente,
    analista,
    documentos,
    formulario,
    historial,
    modelo,
    pagos,
    politica,
    salud,
    sesion,
    solicitudes,
)
from app.seguridad import ConSesion
from app.servicios.limpieza import ConLimpieza
from app.servicios.modelo import obtener_servicio_modelo


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    # Los pipelines se cargan aquí, una sola vez, y no en cada petición
    limpiar_registros()
    app.state.servicio_modelo = obtener_servicio_modelo()
    app.state.dia_limpio = None
    yield


app = FastAPI(title="Riesgo de impago · PD", lifespan=ciclo_de_vida)
app.add_exception_handler(RequestValidationError, errores_de_validacion)
app.add_middleware(SinCopia)
# Abiertas: no muestran datos de ninguna solicitud, o piden su número e identificación (ÁNGEL)
for modulo in (salud, politica, modelo):  # no usan la base de datos
    app.include_router(modulo.router, prefix="/api")
for modulo in (sesion, agente):
    app.include_router(modulo.router, prefix="/api", dependencies=[ConLimpieza])
for modulo in (formulario, historial, solicitudes, documentos, pagos, analista):
    app.include_router(modulo.router, prefix="/api", dependencies=[ConLimpieza, ConSesion])
montar_interfaz(app)
