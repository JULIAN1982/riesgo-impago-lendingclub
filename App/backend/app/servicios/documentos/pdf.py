"""Documento del crédito en PDF."""
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.servicios.documentos.contenido import (
    COLUMNAS,
    MARCA_SIMULACION,
    NOTA,
    TITULO,
    Contenido,
    dinero,
    tasa_en_texto,
)

TINTA, GRIS, BORDE, FONDO = (colors.HexColor(c) for c in ("#18181b", "#52525b", "#e4e4e7", "#f4f4f5"))
ROJO, FONDO_ROJO = colors.HexColor("#7f1d1d"), colors.HexColor("#fee2e2")
MARGEN = 18 * mm
ALTO_ENCABEZADO = 22 * mm
ALTO_MARCA = 9 * mm

NORMAL = ParagraphStyle("normal", fontName="Helvetica", fontSize=9.5, leading=13, textColor=TINTA)
ETIQUETA = ParagraphStyle("etiqueta", parent=NORMAL, fontSize=8, leading=11, textColor=GRIS)
VALOR = ParagraphStyle("valor", parent=NORMAL, fontName="Helvetica-Bold")
SECCION = ParagraphStyle("seccion", parent=VALOR, fontSize=11.5, leading=15, spaceBefore=10, spaceAfter=5)
DERECHA = ParagraphStyle("derecha", parent=NORMAL, alignment=TA_RIGHT)


def _parrafo(texto: str, estilo: ParagraphStyle = NORMAL) -> Paragraph:
    # escape: el nombre del cliente puede traer "&" o "<", que reportlab leería como etiquetas
    return Paragraph(escape(texto), estilo)


def _ficha(datos: list[tuple[str, str]], ancho: float) -> Table:
    """Etiqueta arriba y valor abajo, en columnas iguales."""
    celdas = [[[_parrafo(etiqueta, ETIQUETA), _parrafo(valor, VALOR)] for etiqueta, valor in datos]]
    tabla = Table(celdas, colWidths=[ancho / len(datos)] * len(datos))
    tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), FONDO),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return tabla


def _tabla_plan(c: Contenido, ancho: float) -> Table:
    filas = [COLUMNAS] + [
        [str(f.numero), dinero(f.pago), dinero(f.interes), dinero(f.abono_capital), dinero(f.saldo)]
        for f in c.plan.cuotas
    ]
    tabla = Table(filas, colWidths=[ancho * p for p in (0.12, 0.2, 0.2, 0.24, 0.24)], repeatRows=1)
    tabla.setStyle(
        TableStyle(
            [
                ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 9),
                ("FONT", (0, 1), (-1, -1), "Helvetica", 9),
                ("TEXTCOLOR", (0, 0), (-1, -1), TINTA),
                ("BACKGROUND", (0, 0), (-1, 0), FONDO),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("LINEBELOW", (0, 0), (-1, -1), 0.5, BORDE),
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ]
        )
    )
    return tabla


def _requisitos(c: Contenido, ancho: float) -> list:
    if not c.requisitos:
        return [_parrafo(c.mensaje)]
    tabla = Table([[_parrafo(n), _parrafo(e, DERECHA)] for n, e in c.requisitos], colWidths=[ancho * 0.8, ancho * 0.2])
    tabla.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.5, BORDE), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return [_parrafo(c.mensaje), Spacer(1, 4), tabla]


def _encabezado(c: Contenido):
    """Encabezado y pie de todas las páginas; la marca de simulación va en todas."""

    def dibujar(lienzo, documento) -> None:
        ancho, alto = letter
        lienzo.saveState()
        lienzo.setFillColor(TINTA)
        lienzo.rect(0, alto - ALTO_ENCABEZADO, ancho, ALTO_ENCABEZADO, stroke=0, fill=1)
        lienzo.setFillColor(colors.white)
        lienzo.setFont("Helvetica-Bold", 17)
        lienzo.drawString(MARGEN, alto - 13.5 * mm, TITULO)
        lienzo.setFont("Helvetica", 9.5)
        lienzo.drawRightString(ancho - MARGEN, alto - 10 * mm, f"Solicitud n.º {c.numero}")
        lienzo.drawRightString(ancho - MARGEN, alto - 15 * mm, f"Fecha: {c.fecha:%d/%m/%Y}")
        if c.es_simulacion:
            base = alto - ALTO_ENCABEZADO - ALTO_MARCA
            lienzo.setFillColor(FONDO_ROJO)
            lienzo.rect(0, base, ancho, ALTO_MARCA, stroke=0, fill=1)
            lienzo.setFillColor(ROJO)
            lienzo.setFont("Helvetica-Bold", 11)
            lienzo.drawCentredString(ancho / 2, base + 3.2 * mm, MARCA_SIMULACION)
        lienzo.setFillColor(GRIS)
        lienzo.setFont("Helvetica", 8)
        lienzo.drawRightString(ancho - MARGEN, 10 * mm, f"Página {documento.page}")
        lienzo.restoreState()

    return dibujar


def crear_pdf(c: Contenido) -> bytes:
    salida = BytesIO()
    documento = SimpleDocTemplate(
        salida,
        pagesize=letter,
        leftMargin=MARGEN,
        rightMargin=MARGEN,
        topMargin=ALTO_ENCABEZADO + (ALTO_MARCA if c.es_simulacion else 0) + 4 * mm,
        bottomMargin=17 * mm,
        title=f"{TITULO} - Solicitud {c.numero}",
        lang="es-CO",
    )
    ancho = documento.width - 12  # el marco de reportlab deja 6 puntos a cada lado
    encabezado = _encabezado(c)
    documento.build(
        [
            _parrafo("Datos del cliente", SECCION),
            _ficha([("Nombre", c.nombre), ("Identificación", c.identificacion)], ancho),
            _parrafo("Datos del crédito", SECCION),
            _ficha(
                [
                    ("Monto", dinero(c.monto)),
                    ("Propósito", c.proposito),
                    ("Tasa de interés anual", tasa_en_texto(c.tasa)),
                    ("Plazo", f"{c.plazo} meses"),
                ],
                ancho,
            ),
            _parrafo("Resumen", SECCION),
            _ficha(
                [
                    ("Cuota mensual", dinero(c.plan.cuota)),
                    ("Número de cuotas", str(len(c.plan.cuotas))),
                    ("Total de intereses", dinero(c.plan.total_intereses)),
                    ("Total a pagar", dinero(c.plan.total_pagado)),
                ],
                ancho,
            ),
            KeepTogether(
                [
                    _parrafo("Estado de la solicitud", SECCION),
                    _parrafo(c.estado, VALOR),
                    Spacer(1, 4),
                    *_requisitos(c, ancho),
                ]
            ),
            _parrafo("Cuotas", SECCION),
            _tabla_plan(c, ancho),
            Spacer(1, 6),
            _parrafo(NOTA, ETIQUETA),
        ],
        onFirstPage=encabezado,
        onLaterPages=encabezado,
    )
    return salida.getvalue()
