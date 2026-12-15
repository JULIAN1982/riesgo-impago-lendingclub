"""Historial exportado a Excel: hojas "Historial" y "Filtros"."""
from collections.abc import Iterable
from datetime import datetime, time, timedelta

from openpyxl import Workbook
from openpyxl.styles import Alignment
from openpyxl.worksheet.worksheet import Worksheet

from app.servicios.documentos.contenido import SIN_DATO, en_colombia
from app.servicios.documentos.estilo_excel import FECHA_HORA, FONDO, LINEA, MONEDA, NEGRITA, escribir, guardar
from app.servicios.formulario import nombre_de_opcion
from app.servicios.historial import Filtros
from app.tablas import Solicitud

MODOS = {"cliente_lc": "Cliente LendingClub", "solicitud_nueva": "Solicitud nueva"}
# (título, ancho, formato)
COLUMNAS = [
    ("Fecha", 18, FECHA_HORA),
    ("Cliente", 34, None),
    ("Identificación", 22, None),
    ("Modo", 22, None),
    ("Propósito", 28, None),
    ("Monto", 18, MONEDA),
    ("PD", 10, '0.0" "%'),
    ("Banda", 9, None),
    ("Decisión", 12, None),
]


def _hoja_historial(hoja: Worksheet, solicitudes: Iterable[Solicitud]) -> None:
    for columna, (titulo, ancho, formato) in enumerate(COLUMNAS, start=1):
        celda = escribir(hoja, 1, columna, titulo)
        celda.font, celda.fill, celda.border = NEGRITA, FONDO, LINEA
        celda.alignment = Alignment(horizontal="right" if titulo in ("Monto", "PD") else "left")
        hoja.column_dimensions[celda.column_letter].width = ancho
    for fila, s in enumerate(solicitudes, start=2):
        valores = (
            en_colombia(s.fecha).replace(tzinfo=None),  # Excel no guarda la zona horaria
            s.cliente_nombre or SIN_DATO,
            s.cliente_identificacion or SIN_DATO,
            MODOS[s.modo],
            nombre_de_opcion("purpose", s.entrada.get("purpose")) or SIN_DATO,
            s.monto,
            s.pd,
            s.banda,
            s.decision,
        )
        for columna, (valor, (_, _, formato)) in enumerate(zip(valores, COLUMNAS), start=1):
            celda = escribir(hoja, fila, columna, valor, formato)
            if columna == 1:
                celda.alignment = Alignment(horizontal="left")
    hoja.freeze_panes = "A2"
    hoja.print_title_rows = "1:1"
    hoja.auto_filter.ref = hoja.dimensions


def _fecha_limite(valor: datetime | None, es_final: bool = False) -> str:
    """El límite final es exclusivo: la medianoche del 16 se muestra como el día 15."""
    if valor is None:
        return "Sin límite"
    local = en_colombia(valor)
    if local.time() != time(0):
        return f"{local:%d/%m/%Y %H:%M}"
    return f"{local - timedelta(days=1) if es_final else local:%d/%m/%Y}"


def _hoja_filtros(hoja: Worksheet, f: Filtros, exportado: datetime) -> None:
    datos = [
        ("Fecha y hora de la exportación", en_colombia(exportado).replace(tzinfo=None)),
        ("Desde", _fecha_limite(f.desde)),
        ("Hasta", _fecha_limite(f.hasta, es_final=True)),
        ("Modo", MODOS[f.modo] if f.modo else "Todos"),
        ("Decisión", f.decision or "Todas"),
        ("Banda", f.banda or "Todas"),
        ("Texto de la búsqueda", f.busqueda or "Sin búsqueda"),
    ]
    for fila, (etiqueta, valor) in enumerate(datos, start=1):
        celda = escribir(hoja, fila, 1, etiqueta)
        celda.font, celda.fill = NEGRITA, FONDO
        escribir(hoja, fila, 2, valor, FECHA_HORA if fila == 1 else None).alignment = Alignment(horizontal="left", wrap_text=True)
    escribir(hoja, len(datos) + 2, 1, "Fechas y horas de Colombia.")
    hoja.column_dimensions["A"].width = 34
    hoja.column_dimensions["B"].width = 44


def crear_excel_historial(solicitudes: Iterable[Solicitud], filtros: Filtros, exportado: datetime) -> bytes:
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Historial"
    _hoja_historial(hoja, solicitudes)
    _hoja_filtros(libro.create_sheet("Filtros"), filtros, exportado)
    return guardar(libro)
