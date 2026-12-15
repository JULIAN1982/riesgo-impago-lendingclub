"""Documento del crédito en Excel: hojas "Resumen" y "Plan de pagos".

Los valores son números con formato es-CO, no texto.
"""
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.worksheet import Worksheet

from app.servicios.documentos.contenido import COLUMNAS, MARCA_SIMULACION, NOTA, TITULO, Contenido
from app.servicios.documentos.estilo_excel import FECHA, FONDO, LINEA, MONEDA, NEGRITA, PORCENTAJE, escribir, guardar


def _hoja_resumen(hoja: Worksheet, c: Contenido) -> None:
    fila = 1

    def seccion(titulo: str) -> None:
        nonlocal fila
        fila += 1
        for columna in (1, 2):
            escribir(hoja, fila, columna, titulo if columna == 1 else None).fill = FONDO
        hoja.cell(fila, 1).font = NEGRITA
        fila += 1

    def dato(etiqueta: str, valor: Any, formato: str | None = None) -> None:
        nonlocal fila
        escribir(hoja, fila, 1, etiqueta).alignment = Alignment(wrap_text=True, vertical="top")
        escribir(hoja, fila, 2, valor, formato).alignment = Alignment(horizontal="left", wrap_text=True, vertical="top")
        fila += 1

    if c.es_simulacion:
        marca = escribir(hoja, fila, 1, MARCA_SIMULACION)
        marca.font = Font(bold=True, size=12, color="7F1D1D")
        for columna in (1, 2):
            hoja.cell(fila, columna).fill = PatternFill("solid", fgColor="FEE2E2")
        fila += 1

    escribir(hoja, fila, 1, TITULO).font = Font(bold=True, size=16, color="18181B")
    fila += 1
    dato("Fecha", c.fecha.date(), FECHA)
    dato("Número de solicitud", c.numero)

    seccion("Datos del cliente")
    dato("Nombre", c.nombre)
    dato("Identificación", c.identificacion)

    seccion("Datos del crédito")
    dato("Monto", c.monto, MONEDA)
    dato("Propósito", c.proposito)
    dato("Tasa de interés anual", c.tasa / 100, PORCENTAJE)
    dato("Plazo (meses)", c.plazo)

    seccion("Resumen")
    dato("Cuota mensual", c.plan.cuota, MONEDA)
    dato("Número de cuotas", len(c.plan.cuotas))
    dato("Total de intereses", c.plan.total_intereses, MONEDA)
    dato("Total a pagar", c.plan.total_pagado, MONEDA)

    seccion("Estado de la solicitud")
    dato("Estado", c.estado)
    escribir(hoja, fila, 1, c.mensaje).alignment = Alignment(wrap_text=True, vertical="top")
    hoja.merge_cells(start_row=fila, start_column=1, end_row=fila, end_column=2)
    hoja.row_dimensions[fila].height = 32  # Excel no ajusta solo el alto de las celdas combinadas
    fila += 1
    for nombre, estado in c.requisitos:
        dato(nombre, estado)

    fila += 1
    escribir(hoja, fila, 1, NOTA).font = Font(italic=True, color="52525B")
    hoja.column_dimensions["A"].width = 44
    hoja.column_dimensions["B"].width = 34


def _hoja_plan(hoja: Worksheet, c: Contenido) -> None:
    for columna, titulo in enumerate(COLUMNAS, start=1):
        celda = escribir(hoja, 1, columna, titulo)
        celda.font, celda.fill, celda.border = NEGRITA, FONDO, LINEA
        celda.alignment = Alignment(horizontal="left" if columna == 1 else "right")
        hoja.column_dimensions[celda.column_letter].width = 10 if columna == 1 else 18
    for fila, f in enumerate(c.plan.cuotas, start=2):
        escribir(hoja, fila, 1, f.numero).alignment = Alignment(horizontal="left")
        for columna, valor in enumerate((f.pago, f.interes, f.abono_capital, f.saldo), start=2):
            escribir(hoja, fila, columna, valor, MONEDA)

    ultima = len(c.plan.cuotas) + 1
    escribir(hoja, ultima + 1, 1, "Total")
    for columna in "BCD":  # Pago, Interés y Abono a capital; el saldo no se suma
        hoja[f"{columna}{ultima + 1}"] = f"=SUM({columna}2:{columna}{ultima})"  # Excel en español la muestra como SUMA
        hoja[f"{columna}{ultima + 1}"].number_format = MONEDA
    for celda in hoja[ultima + 1]:
        celda.font, celda.fill = NEGRITA, FONDO
    hoja.freeze_panes = "A2"
    hoja.print_title_rows = "1:1"


def crear_excel(c: Contenido) -> bytes:
    libro = Workbook()
    resumen = libro.active
    resumen.title = "Resumen"
    _hoja_resumen(resumen, c)
    _hoja_plan(libro.create_sheet("Plan de pagos"), c)
    return guardar(libro)
