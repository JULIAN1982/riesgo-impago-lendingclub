"""Filtros, búsqueda e indicadores del historial."""
import re
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import ColumnElement, Select, and_, func, or_, select
from sqlalchemy.orm import Session

from app.servicios.formulario import obtener_opciones
from app.servicios.texto import normalizar
from app.tablas import Solicitud

MAXIMO_ID = 2**31 - 1


@dataclass(frozen=True)
class Filtros:
    desde: datetime | None = None  # inclusive
    hasta: datetime | None = None  # exclusive
    modo: str | None = None
    decision: str | None = None
    banda: str | None = None
    busqueda: str | None = None


@dataclass(frozen=True)
class Indicadores:
    """Proporciones (0-1); None si no hay solicitudes."""

    total: int
    pd_promedio: float | None
    aprobadas: float | None
    en_revision: float | None
    rechazadas: float | None


def _contiene(columna: ColumnElement[str], texto: str) -> ColumnElement[bool]:
    # En SQL Server "[" también es comodín de LIKE
    literal = re.sub(r"([%_\[/])", r"/\1", texto)
    return columna.like(f"%{literal}%", escape="/")


def _coincide(busqueda: str) -> ColumnElement[bool]:
    """Nombre, identificación, propósito, subgrado o número de solicitud."""
    texto = normalizar(busqueda)
    # Cada palabra por separado: "ana nanez" encuentra a "Ana María Ñáñez"
    opciones = [and_(*(_contiene(Solicitud.cliente_nombre_busqueda, palabra) for palabra in texto.split()))]

    identificacion = re.sub(r"[\s.\-]", "", texto)  # se puede pegar como 12.345.678
    if identificacion:
        opciones.append(_contiene(func.lower(Solicitud.cliente_identificacion), identificacion))

    propositos = [o["valor"] for o in obtener_opciones()["purpose"] if texto in normalizar(o["nombre_es"])]
    if propositos:
        opciones.append(Solicitud.entrada["purpose"].as_string().in_(propositos))
    if re.fullmatch(r"[a-g][1-5]", texto):
        opciones.append(Solicitud.entrada["sub_grade"].as_string() == texto.upper())
    if re.fullmatch(r"[0-9]{1,10}", texto) and int(texto) <= MAXIMO_ID:
        opciones.append(Solicitud.id == int(texto))
    return or_(*opciones)


def condiciones(f: Filtros) -> list[ColumnElement[bool]]:
    resultado = []
    if f.desde:
        resultado.append(Solicitud.fecha >= f.desde.astimezone(timezone.utc))
    if f.hasta:
        resultado.append(Solicitud.fecha < f.hasta.astimezone(timezone.utc))
    if f.modo:
        resultado.append(Solicitud.modo == f.modo)
    if f.decision:
        resultado.append(Solicitud.decision == f.decision)
    if f.banda:
        resultado.append(Solicitud.banda == f.banda)
    if f.busqueda:
        resultado.append(_coincide(f.busqueda))
    return resultado


def consulta(f: Filtros) -> Select[tuple[Solicitud]]:
    """De la más reciente a la más antigua."""
    return select(Solicitud).where(*condiciones(f)).order_by(Solicitud.fecha.desc(), Solicitud.id.desc())


def calcular_indicadores(sesion: Session, f: Filtros) -> Indicadores:
    filas = sesion.execute(
        select(Solicitud.decision, func.count(), func.sum(Solicitud.pd)).where(*condiciones(f)).group_by(Solicitud.decision)
    ).all()
    cantidades = {decision: cantidad for decision, cantidad, _ in filas}
    total = sum(cantidades.values())
    if total == 0:
        return Indicadores(0, None, None, None, None)
    return Indicadores(
        total=total,
        pd_promedio=sum(float(suma) for *_, suma in filas) / total,
        aprobadas=cantidades.get("Aprobar", 0) / total,
        en_revision=cantidades.get("Revisar", 0) / total,
        rechazadas=cantidades.get("Rechazar", 0) / total,
    )
