"""Historial de solicitudes: lista con indicadores y exportación a Excel."""
from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Response
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from app.dependencias import Sesion
from app.esquemas import Banda, Decision, PaginaSolicitudes, SolicitudResumen
from app.rutas.documentos import TIPO_EXCEL
from app.rutas.solicitudes import datos_basicos
from app.servicios.documentos.historial import crear_excel_historial
from app.servicios.historial import Filtros, calcular_indicadores, consulta
from app.servicios.modelo import Modo
from app.tablas import ahora_utc

router = APIRouter(prefix="/solicitudes", tags=["historial"])

Fecha = Annotated[
    AwareDatetime | None,
    Field(ge=datetime(2000, 1, 1, tzinfo=timezone.utc), le=datetime(2100, 1, 1, tzinfo=timezone.utc)),
]


class FiltrosHistorial(BaseModel):
    """Van en el cuerpo: en la dirección, el nombre o la identificación buscados quedarían en los registros."""

    model_config = ConfigDict(extra="forbid")

    desde: Annotated[Fecha, Field(description="Inclusive, con zona horaria")] = None
    hasta: Annotated[Fecha, Field(description="Exclusive, con zona horaria")] = None
    modo: Modo | None = None
    decision: Decision | None = None
    banda: Banda | None = None
    busqueda: Annotated[
        str | None, Field(max_length=100, description="Nombre, identificación, propósito, subgrado o número de solicitud")
    ] = None

    def filtros(self) -> Filtros:
        texto = " ".join((self.busqueda or "").replace("\x00", "").split())
        modo = self.modo.value if self.modo else None
        return Filtros(self.desde, self.hasta, modo, self.decision, self.banda, texto or None)


class PeticionHistorial(FiltrosHistorial):
    pagina: Annotated[int, Field(ge=1, le=1_000_000)] = 1
    tamano: Annotated[int, Field(ge=1, le=100)] = 20


@router.post("/buscar")
def historial(peticion: PeticionHistorial, sesion: Sesion) -> PaginaSolicitudes:
    """De la más reciente a la más antigua. Los indicadores cuentan todo lo filtrado, no solo la página."""
    filtros, pagina, tamano = peticion.filtros(), peticion.pagina, peticion.tamano
    indicadores = calcular_indicadores(sesion, filtros)
    filas = sesion.scalars(consulta(filtros).offset((pagina - 1) * tamano).limit(tamano))
    return PaginaSolicitudes(
        total=indicadores.total,
        pagina=pagina,
        tamano=tamano,
        indicadores=indicadores,
        elementos=[SolicitudResumen.model_validate(datos_basicos(s)) for s in filas],
    )


@router.post("/exportar.xlsx", response_class=Response)
def exportar(peticion: FiltrosHistorial, sesion: Sesion) -> Response:
    """Todas las solicitudes filtradas, no solo la página visible."""
    filtros = peticion.filtros()
    contenido = crear_excel_historial(sesion.scalars(consulta(filtros)), filtros, ahora_utc())
    cabeceras = {"Content-Disposition": 'attachment; filename="historial_solicitudes.xlsx"'}
    return Response(contenido, media_type=TIPO_EXCEL, headers=cabeceras)
