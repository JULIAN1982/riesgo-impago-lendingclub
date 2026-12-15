"""Tablas de la aplicación, con tipos portables entre SQL Server y PostgreSQL."""
from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Numeric, String, Unicode, UnicodeText
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.base_datos import Base
from app.servicios.texto import normalizar


def ahora_utc() -> datetime:
    return datetime.now(timezone.utc)


class Solicitud(Base):
    __tablename__ = "solicitudes"

    id: Mapped[int] = mapped_column(primary_key=True)
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora_utc, index=True)
    # Datos del cliente: no entran al modelo. Vacíos solo en solicitudes anteriores a estos campos
    cliente_identificacion: Mapped[str | None] = mapped_column(String(20))
    cliente_nombre: Mapped[str | None] = mapped_column(Unicode(100))
    # Copia en minúsculas y sin tildes, para buscar igual en cualquier base. La llena _copiar_nombre
    cliente_nombre_busqueda: Mapped[str | None] = mapped_column(Unicode(200))
    autorizacion_datos: Mapped[bool | None] = mapped_column(Boolean)
    fecha_autorizacion: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    modo: Mapped[str] = mapped_column(String(20))
    entrada: Mapped[dict[str, Any]] = mapped_column(JSON)
    monto: Mapped[float] = mapped_column(Numeric(14, 2, asdecimal=False))
    tasa: Mapped[float] = mapped_column(Numeric(9, 6, asdecimal=False))
    cuota: Mapped[float] = mapped_column(Numeric(14, 2, asdecimal=False))
    pd: Mapped[float] = mapped_column(Numeric(16, 15, asdecimal=False))
    banda: Mapped[str] = mapped_column(String(1))
    grado: Mapped[str] = mapped_column(String(1))
    decision: Mapped[str] = mapped_column(String(10))
    ganancia_esperada: Mapped[float] = mapped_column(Numeric(16, 15, asdecimal=False))
    version_modelo: Mapped[str] = mapped_column(Unicode(80))

    requisitos: Mapped[list["RequisitoSolicitud"]] = relationship(
        back_populates="solicitud", cascade="all, delete-orphan", order_by="RequisitoSolicitud.id"
    )

    @validates("cliente_nombre")
    def _copiar_nombre(self, _: str, nombre: str | None) -> str | None:
        self.cliente_nombre_busqueda = normalizar(nombre) if nombre else None
        return nombre


class RequisitoSolicitud(Base):
    __tablename__ = "requisitos_solicitud"

    id: Mapped[int] = mapped_column(primary_key=True)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id"), index=True)
    nombre: Mapped[str] = mapped_column(Unicode(150))
    estado: Mapped[str] = mapped_column(String(12))
    fecha_actualizacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=ahora_utc, onupdate=ahora_utc
    )

    solicitud: Mapped[Solicitud] = relationship(back_populates="requisitos")


class MensajeAgente(Base):
    """Un mensaje del chat con ÁNGEL. Las filas con el mismo conversacion_id forman una conversación."""

    __tablename__ = "conversaciones_agente"

    id: Mapped[int] = mapped_column(primary_key=True)
    conversacion_id: Mapped[str] = mapped_column(String(36), index=True)
    # Vacío cuando se conversa sin una solicitud vinculada
    solicitud_id: Mapped[int | None] = mapped_column(ForeignKey("solicitudes.id"), index=True)
    rol: Mapped[str] = mapped_column(String(10))  # usuario o angel
    contenido: Mapped[str] = mapped_column(UnicodeText)
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora_utc, index=True)


class SesionAcceso(Base):
    """Sesión abierta con una clave. Solo se guarda la huella del token, nunca el token."""

    __tablename__ = "sesiones_acceso"

    huella: Mapped[str] = mapped_column(String(64), primary_key=True)
    rol: Mapped[str] = mapped_column(String(10))  # asesor o analista
    expira: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class IntentoFallido(Base):
    """Claves e identificaciones equivocadas, para el bloqueo temporal. Se borran al vencer."""

    __tablename__ = "intentos_fallidos"

    id: Mapped[int] = mapped_column(primary_key=True)
    ambito: Mapped[str] = mapped_column(String(20))  # clave o solicitud
    origen: Mapped[str] = mapped_column(String(45))  # dirección de red
    fecha: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora_utc)


class ControlLimpieza(Base):
    """Una sola fila (id 1), creada por la migración: último día limpiado y números de los casos de ejemplo."""

    __tablename__ = "control_limpieza"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    dia: Mapped[date | None] = mapped_column(Date)  # de Colombia; vacío si nunca se ha limpiado
    casos: Mapped[list[int]] = mapped_column(JSON)
