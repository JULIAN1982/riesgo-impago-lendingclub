"""Esquemas de entrada y salida de la API."""
import re
from datetime import datetime, timezone
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, BaseModel, BeforeValidator, ConfigDict, Field, StrictBool, model_validator

from app.servicios.formulario import obtener_opciones
from app.servicios.modelo import PLAZO_MESES, Modo
from app.servicios.pagos import a_centavos

Decision = Literal["Aprobar", "Revisar", "Rechazar"]
Banda = Literal["A", "B", "C", "D", "E"]
EstadoRequisito = Literal["pendiente", "completo", "en_espera"]


def _opcion_de(variable: str):
    def validar(valor: str | None) -> str | None:
        validos = [o["valor"] for o in obtener_opciones()[variable]]
        if valor is not None and valor not in validos:
            raise ValueError(f"Opción no válida. Usa una de: {', '.join(validos)}")
        return valor

    return AfterValidator(validar)


def _validar_plazo(valor: int) -> int:
    if valor != PLAZO_MESES:
        raise ValueError(f"El plazo solo puede ser de {PLAZO_MESES} meses")
    return valor


def en_utc(valor: datetime) -> datetime:
    # SQLite no guarda la zona horaria; la app siempre escribe en UTC
    return valor.replace(tzinfo=timezone.utc) if valor.tzinfo is None else valor.astimezone(timezone.utc)


Dinero = Annotated[float, AfterValidator(lambda v: float(a_centavos(v)))]
Monto = Annotated[Dinero, Field(ge=0.01, le=10_000_000, allow_inf_nan=False)]
Tasa = Annotated[float, Field(gt=0, le=100, allow_inf_nan=False)]
Plazo = Annotated[int, AfterValidator(_validar_plazo)]
NoNegativo = Annotated[float, Field(ge=0, allow_inf_nan=False)]
Fico = Annotated[float, Field(ge=300, le=850)]
FechaUTC = Annotated[datetime, AfterValidator(en_utc)]
Subgrado = Annotated[
    str,
    BeforeValidator(lambda v: v.strip().upper() if isinstance(v, str) else v),
    Field(pattern="^[A-G][1-5]$"),
]


class DatosSolicitud(BaseModel):
    """Campos crudos. Los que falten los imputa el pipeline; la cuota la calcula el backend."""

    model_config = ConfigDict(extra="forbid")

    sub_grade: Subgrado | None = None
    purpose: Annotated[str | None, _opcion_de("purpose")] = None
    home_ownership: Annotated[str | None, _opcion_de("home_ownership")] = None
    annual_inc: NoNegativo | None = None
    dti: NoNegativo | None = None
    fico_range_low: Fico | None = None
    fico_range_high: Fico | None = None
    inq_last_6mths: NoNegativo | None = None
    acc_open_past_24mths: NoNegativo | None = None
    revol_util: NoNegativo | None = None
    revol_bal: NoNegativo | None = None
    bc_open_to_buy: NoNegativo | None = None
    bc_util: NoNegativo | None = None
    percent_bc_gt_75: Annotated[float, Field(ge=0, le=100)] | None = None
    total_acc: NoNegativo | None = None
    num_actv_rev_tl: NoNegativo | None = None
    num_tl_op_past_12m: NoNegativo | None = None
    mort_acc: NoNegativo | None = None
    mo_sin_old_il_acct: NoNegativo | None = None
    mo_sin_rcnt_rev_tl_op: NoNegativo | None = None
    mo_sin_rcnt_tl: NoNegativo | None = None
    mths_since_recent_bc: NoNegativo | None = None
    mths_since_recent_inq: NoNegativo | None = None


def _validar_identificacion(valor: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9]{5,20}", valor):
        raise ValueError("Usa solo letras y números, sin espacios, entre 5 y 20 caracteres")
    return valor


def _validar_nombre(valor: str) -> str:
    valor = " ".join(valor.split())
    if not 3 <= len(valor) <= 100 or not valor.isprintable():
        raise ValueError("Escribe el nombre completo, entre 3 y 100 caracteres")
    return valor


def _validar_autorizacion(valor: bool) -> bool:
    if not valor:
        raise ValueError("El cliente debe autorizar el tratamiento de sus datos personales")
    return valor


class DatosCliente(BaseModel):
    """Datos personales del cliente. No entran al modelo ni cambian la PD."""

    model_config = ConfigDict(extra="forbid")

    identificacion: Annotated[str, AfterValidator(_validar_identificacion)]
    nombre: Annotated[str, AfterValidator(_validar_nombre)]
    autorizacion_datos: Annotated[StrictBool, AfterValidator(_validar_autorizacion)]


class PeticionEvaluar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cliente: DatosCliente
    modo: Modo
    datos: DatosSolicitud
    monto: Monto
    tasa: Tasa

    @model_validator(mode="after")
    def _exigir_subgrado(self):
        if self.modo is Modo.CLIENTE_LC and self.datos.sub_grade is None:
            raise ValueError("El subgrado (A1 a G5) es obligatorio en el modo cliente_lc")
        return self


class Requisito(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    estado: EstadoRequisito
    fecha_actualizacion: FechaUTC


class SolicitudResumen(BaseModel):
    id: int
    fecha: FechaUTC
    cliente_identificacion: str | None
    cliente_nombre: str | None
    autorizacion_datos: bool | None
    fecha_autorizacion: FechaUTC | None
    modo: Modo
    proposito: str | None  # en español
    monto: float
    tasa: float
    cuota: Dinero
    pd: float
    banda: Banda
    grado: str
    grado_deducido: bool
    decision: Decision
    ganancia_esperada: float
    version_modelo: str


class SolicitudEvaluada(SolicitudResumen):
    mensaje: str
    aviso: str | None
    requisitos: list[Requisito]


class SolicitudDetalle(SolicitudEvaluada):
    entrada: dict[str, Any]


class IndicadoresHistorial(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    total: int
    pd_promedio: float | None
    aprobadas: float | None
    en_revision: float | None
    rechazadas: float | None


class PaginaSolicitudes(BaseModel):
    total: int
    pagina: int
    tamano: int
    indicadores: IndicadoresHistorial
    elementos: list[SolicitudResumen]


class CambioRequisito(BaseModel):
    model_config = ConfigDict(extra="forbid")

    estado: EstadoRequisito


class FilaPlan(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    numero: int
    pago: Dinero
    interes: Dinero
    abono_capital: Dinero
    saldo: Dinero


class FilaAbono(FilaPlan):
    abono_extra: Dinero


class PlanPagos(BaseModel):
    monto: float
    tasa: float
    plazo: int
    cuota: Dinero
    total_intereses: Dinero
    total_pagado: Dinero
    cuotas: list[FilaPlan]


class PeticionAbono(BaseModel):
    model_config = ConfigDict(extra="forbid")

    monto: Monto
    tasa: Tasa
    abono: Monto
    cuota_numero: Annotated[int, Field(ge=1, le=PLAZO_MESES)]


class SimulacionAbono(BaseModel):
    cuota: Dinero
    abono_aplicado: Dinero
    cuota_final: int
    total_intereses: Dinero
    intereses_ahorrados: Dinero
    total_pagado: Dinero
    cuotas: list[FilaAbono]


class ContribucionShap(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    variable: str
    nombre_es: str
    nombre_en: str
    valor: float | str | None
    contribucion: float


class ExplicacionShap(BaseModel):
    """Solo para la vista del analista."""

    solicitud_id: int
    modo: Modo
    version_modelo: str
    pd: float
    escala: str
    base: float
    contribuciones: list[ContribucionShap]
