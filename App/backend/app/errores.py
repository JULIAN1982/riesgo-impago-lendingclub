"""Errores de validación en español, con la forma {detail: [{campo, mensaje}]}."""
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

MENSAJES = {
    "missing": "Este campo es obligatorio",
    "extra_forbidden": "Campo no reconocido",
    "greater_than": "Debe ser mayor que {gt}",
    "greater_than_equal": "Debe ser mayor o igual que {ge}",
    "less_than_equal": "Debe ser menor o igual que {le}",
    "finite_number": "Debe ser un número finito",
    "float_type": "Debe ser un número",
    "float_parsing": "Debe ser un número",
    "int_type": "Debe ser un número entero",
    "int_parsing": "Debe ser un número entero",
    "int_from_float": "Debe ser un número entero",
    "string_type": "Debe ser un texto",
    "bool_type": "Debe ser verdadero o falso",
    "string_pattern_mismatch": "El formato no es válido",
    "enum": "Opción no válida. Usa una de: {expected}",
    "literal_error": "Opción no válida. Usa una de: {expected}",
    "timezone_aware": "La fecha debe incluir la zona horaria",
    "json_invalid": "El cuerpo no es un JSON válido",
    "value_error": "{error}",
}


async def errores_de_validacion(_: Request, exc: RequestValidationError) -> JSONResponse:
    detalle = []
    for error in exc.errors():
        plantilla = MENSAJES.get(error["type"], "Valor no válido")
        # loc empieza con "body", "query" o "path", que no le dice nada al usuario
        campo = ".".join(str(parte) for parte in error["loc"][1:])
        detalle.append({"campo": campo, "mensaje": plantilla.format(**error.get("ctx", {}))})
    return JSONResponse(status_code=422, content={"detail": detalle})
