"""Contenido del documento del crédito, común al PDF y al Excel.

NO incluye PD, banda ni ganancia esperada (CLAUDE.md, sección 10).
"""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.servicios.formulario import nombre_de_opcion
from app.servicios.modelo import PLAZO_MESES
from app.servicios.pagos import Plan, a_centavos, calcular_plan
from app.servicios.requisitos import MENSAJES
from app.tablas import Solicitud

HORA_COLOMBIA = timezone(timedelta(hours=-5))  # sin horario de verano
TITULO = "Plan de pagos"
MARCA_SIMULACION = "Simulación: la solicitud no fue aprobada"
NOTA = "La última cuota ajusta los centavos del redondeo."
SIN_DATO = "No registrado"
SIN_REQUISITOS = "No hay requisitos pendientes."
COLUMNAS = ["Cuota", "Pago", "Interés", "Abono a capital", "Saldo"]
ESTADOS_SOLICITUD = {"Aprobar": "Aprobada", "Revisar": "En revisión manual", "Rechazar": "No aprobada"}
ESTADOS_REQUISITO = {"pendiente": "Pendiente", "en_espera": "En espera"}


@dataclass(frozen=True)
class Contenido:
    numero: int
    fecha: datetime
    nombre: str
    identificacion: str
    monto: Decimal
    proposito: str
    tasa: Decimal  # en porcentaje
    plazo: int
    plan: Plan
    estado: str
    mensaje: str  # va antes de la lista de requisitos
    requisitos: list[tuple[str, str]]
    es_simulacion: bool


def en_colombia(fecha: datetime) -> datetime:
    if fecha.tzinfo is None:
        fecha = fecha.replace(tzinfo=timezone.utc)  # SQLite no guarda la zona
    return fecha.astimezone(HORA_COLOMBIA)


def mensaje_de_estado(decision: str, hay_pendientes: bool) -> str:
    """El mismo mensaje de la pantalla; si ya se completó todo, no se anuncia una lista vacía."""
    return MENSAJES[decision] if hay_pendientes or decision == "Rechazar" else SIN_REQUISITOS


def crear_contenido(s: Solicitud) -> Contenido:
    requisitos = [(r.nombre, ESTADOS_REQUISITO[r.estado]) for r in s.requisitos if r.estado != "completo"]
    return Contenido(
        numero=s.id,
        fecha=en_colombia(s.fecha),
        nombre=s.cliente_nombre or SIN_DATO,
        identificacion=s.cliente_identificacion or SIN_DATO,
        monto=a_centavos(s.monto),
        proposito=nombre_de_opcion("purpose", s.entrada.get("purpose")) or SIN_DATO,
        tasa=Decimal(str(s.tasa)),
        plazo=PLAZO_MESES,
        plan=calcular_plan(s.monto, s.tasa, PLAZO_MESES),
        estado=ESTADOS_SOLICITUD[s.decision],
        mensaje=mensaje_de_estado(s.decision, bool(requisitos)),
        requisitos=requisitos,
        es_simulacion=s.decision == "Rechazar",
    )


def _formato_es(texto: str) -> str:
    return texto.replace(",", "_").replace(".", ",").replace("_", ".")


def dinero(valor: Decimal) -> str:
    """$12.000,00"""
    return f"${_formato_es(f'{valor:,.2f}')}"


def tasa_en_texto(tasa: Decimal) -> str:
    """11,5 % · 5,0 % · 6,03 %"""
    texto = f"{tasa.normalize():f}"
    return f"{_formato_es(texto if '.' in texto else f'{texto}.0')} %"
