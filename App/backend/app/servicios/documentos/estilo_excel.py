"""Formatos y estilos comunes de los archivos de Excel."""
from io import BytesIO
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Border, Font, PatternFill, Side
from openpyxl.worksheet.worksheet import Worksheet

MONEDA = "[$$-240A]#,##0.00"  # 240A: español de Colombia
PORCENTAJE = '0.0###" "%'
FECHA = "dd/mm/yyyy"
FECHA_HORA = "dd/mm/yyyy hh:mm"

NEGRITA = Font(bold=True, color="18181B")
FONDO = PatternFill("solid", fgColor="F4F4F5")
LINEA = Border(bottom=Side(style="thin", color="E4E4E7"))


def escribir(hoja: Worksheet, fila: int, columna: int, valor: Any, formato: str | None = None):
    celda = hoja.cell(fila, columna, valor)
    if isinstance(valor, str):
        celda.data_type = "s"  # un nombre que empiece por "=" no se debe leer como fórmula
    if formato:
        celda.number_format = formato
    return celda


def guardar(libro: Workbook) -> bytes:
    for hoja in libro.worksheets:
        hoja.sheet_view.showGridLines = False
        hoja.page_setup.fitToHeight = 0
        hoja.sheet_properties.pageSetUpPr.fitToPage = True
    salida = BytesIO()
    libro.save(salida)
    return salida.getvalue()
