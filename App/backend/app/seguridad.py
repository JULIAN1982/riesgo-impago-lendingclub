"""Acceso a la aplicación (CLAUDE.md, sección 8): sesión en una cookie, con el rol de la clave escrita.

Con MODO_DEMO=true no se piden claves: se elige el rol. Lo demás (sesión, permisos de cada rol, bloqueo de ÁNGEL) es igual.
"""
import hashlib
import os
import secrets
from collections.abc import Callable
from datetime import timedelta
from enum import StrEnum
from ipaddress import ip_address
from threading import Lock
from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, Request
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.base_datos import obtener_sesion
from app.tablas import IntentoFallido, SesionAcceso, ahora_utc

COOKIE = "sesion"
DURACION = timedelta(hours=8)
MAX_INTENTOS = 5
BLOQUEO = timedelta(minutes=15)
_CERROJO = Lock()

FALTA_SESION = "Inicia sesión para continuar."
SOLO_ANALISTA = "Esta acción es solo para el analista."


class Rol(StrEnum):
    ASESOR = "asesor"
    ANALISTA = "analista"  # puede todo lo del asesor


_VARIABLES = {Rol.ASESOR: "CLAVE_ASESOR", Rol.ANALISTA: "CLAVE_ANALISTA"}


def modo_demo() -> bool:
    """Solo con "true": si falta o está mal escrito, se piden las claves."""
    return os.environ.get("MODO_DEMO", "").strip().lower() == "true"


# Hace las veces de clave en la huella. Ninguna clave real puede ser igual: una variable de entorno no admite \0.
_SECRETO_DEMO = "\0demo"


def _claves() -> dict[Rol, str]:
    """Las configuradas en el servidor. Un rol sin clave no puede entrar."""
    claves = {rol: os.environ[variable] for rol, variable in _VARIABLES.items() if os.environ.get(variable)}
    if not claves:
        raise HTTPException(503, "El acceso no está configurado en el servidor (CLAVE_ASESOR y CLAVE_ANALISTA).")
    if len(set(claves.values())) < len(claves):
        raise HTTPException(503, "CLAVE_ASESOR y CLAVE_ANALISTA deben ser distintas.")
    return claves


# --- Bloqueo por intentos fallidos


def _origen(request: Request) -> str:
    """Dirección de red de quien hace la petición.

    En Render todas llegan desde su proxy: la real viene en el encabezado que diga ENCABEZADO_IP. No sirve
    X-Forwarded-For, porque Render conserva lo que el visitante escriba ahí y bastaría cambiarlo para evitar el bloqueo.
    """
    encabezado = os.environ.get("ENCABEZADO_IP", "").strip()
    if encabezado:
        try:
            return str(ip_address(request.headers.get(encabezado, "").strip()))
        except ValueError:
            pass  # falta o no es una dirección: se usa la de la conexión
    return request.client.host if request.client else "desconocido"


def verificar_con_limite[T](
    sesion: Session, ambito: str, request: Request, verificar: Callable[[], T | None]
) -> T | None:
    """Ejecuta `verificar` si no hay bloqueo y anota el fallo cuando devuelve None.

    Un acierto no reinicia la cuenta: si lo hiciera, quien tiene una clave podría adivinar la otra sin límite.
    """
    origen = _origen(request)
    with _CERROJO:  # sin él, varios intentos a la vez pasarían el conteo antes de que se anote el primero
        fallidos = sesion.scalar(
            select(func.count()).where(
                IntentoFallido.ambito == ambito,
                IntentoFallido.origen == origen,
                IntentoFallido.fecha > ahora_utc() - BLOQUEO,
            )
        )
        if fallidos >= MAX_INTENTOS:
            minutos = BLOQUEO.seconds // 60
            raise HTTPException(429, f"Demasiados intentos fallidos. Espera {minutos} minutos e intenta de nuevo.")
        resultado = verificar()
        if resultado is None:
            # La dirección de red solo se guarda mientras hace falta
            sesion.execute(delete(IntentoFallido).where(IntentoFallido.fecha <= ahora_utc() - BLOQUEO))
            sesion.add(IntentoFallido(ambito=ambito, origen=origen))
            sesion.commit()
    return resultado


# --- Sesiones


def _huella(token: str, clave: str) -> str:
    """Lo único que se guarda del token. Incluye la clave: si cambia en el servidor, sus sesiones dejan de servir.

    Por lo mismo, las sesiones del modo demostración no sirven al apagarlo.
    """
    return hashlib.sha256(f"{token}:{clave}".encode()).hexdigest()


def _abrir_sesion(sesion: Session, rol: Rol, secreto: str) -> tuple[str, SesionAcceso]:
    sesion.execute(delete(SesionAcceso).where(SesionAcceso.expira <= ahora_utc()))
    token = secrets.token_urlsafe(32)
    acceso = SesionAcceso(huella=_huella(token, secreto), rol=rol.value, expira=ahora_utc() + DURACION)
    sesion.add(acceso)
    sesion.commit()
    return token, acceso


def iniciar_sesion_demo(sesion: Session, rol: Rol) -> tuple[str, SesionAcceso]:
    if not modo_demo():
        raise HTTPException(403, "El modo demostración está apagado: entra con tu clave.")
    return _abrir_sesion(sesion, rol, _SECRETO_DEMO)


def iniciar_sesion(sesion: Session, clave: str, request: Request) -> tuple[str, SesionAcceso]:
    if modo_demo():
        raise HTTPException(409, "En modo demostración no se usan claves: elige un rol.")
    claves = _claves()

    def reconocer() -> Rol | None:
        return next((r for r, c in claves.items() if secrets.compare_digest(clave.encode(), c.encode())), None)

    rol = verificar_con_limite(sesion, "clave", request, reconocer)
    if rol is None:
        raise HTTPException(401, "La clave no es correcta.")
    return _abrir_sesion(sesion, rol, claves[rol])


def _buscar(sesion: Session, token: str | None) -> SesionAcceso | None:
    if not token:
        return None
    secretos = [_SECRETO_DEMO] if modo_demo() else _claves().values()
    huellas = [_huella(token, secreto) for secreto in secretos]
    return sesion.scalar(
        select(SesionAcceso).where(SesionAcceso.huella.in_(huellas), SesionAcceso.expira > ahora_utc())
    )


def cerrar_sesion(sesion: Session, acceso: SesionAcceso | None) -> None:
    if acceso is not None:
        sesion.delete(acceso)
        sesion.commit()


# --- Dependencias de las rutas


def _sesion_activa(
    sesion: Annotated[Session, Depends(obtener_sesion)], token: Annotated[str | None, Cookie(alias=COOKIE)] = None
) -> SesionAcceso | None:
    return _buscar(sesion, token)


SesionActiva = Annotated[SesionAcceso | None, Depends(_sesion_activa)]


def exigir_sesion(acceso: SesionActiva) -> SesionAcceso:
    if acceso is None:
        raise HTTPException(401, FALTA_SESION)
    return acceso


SesionObligatoria = Annotated[SesionAcceso, Depends(exigir_sesion)]


def exigir_analista(acceso: SesionObligatoria) -> None:
    if acceso.rol != Rol.ANALISTA:
        raise HTTPException(403, SOLO_ANALISTA)


ConSesion = Depends(exigir_sesion)
SoloAnalista = Depends(exigir_analista)
