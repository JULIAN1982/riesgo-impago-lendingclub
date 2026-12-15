"""Mensaje y requisitos de cada decisión (CLAUDE.md, sección 7)."""
REVISION_ANALISTA = "Revisión del analista"
DIAS_PARA_VOLVER = 90  # desde la fecha de la evaluación

MENSAJES = {
    "Aprobar": "Tu solicitud fue aprobada. Para el desembolso falta:",
    "Revisar": "Tu solicitud está en revisión manual. Para que un analista la cierre falta:",
    "Rechazar": (
        "La solicitud no cumple la política de crédito en este momento. "
        f"Puedes volver a solicitar en {DIAS_PARA_VOLVER} días."
    ),
}

# (nombre, estado inicial)
REQUISITOS: dict[str, list[tuple[str, str]]] = {
    "Aprobar": [
        ("Verificación de identidad", "pendiente"),
        ("Firma del contrato", "pendiente"),
    ],
    "Revisar": [
        ("Verificación de identidad", "pendiente"),
        ("Soporte de ingresos (certificado laboral o declaración de renta)", "pendiente"),
        ("Extractos bancarios de los últimos 3 meses", "pendiente"),
        (REVISION_ANALISTA, "en_espera"),
    ],
    "Rechazar": [],
}
