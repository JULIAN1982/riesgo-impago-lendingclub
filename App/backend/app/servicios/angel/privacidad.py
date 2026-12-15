"""El nombre y la identificación del cliente nunca se envían a OpenRouter (CLAUDE.md, sección 14)."""
import re

from app.servicios.texto import normalizar
from app.tablas import Solicitud

OMITIDO = "[dato personal omitido]"
# No identifican a nadie; "angel" es además el nombre del asistente
_PALABRAS_COMUNES = {"del", "las", "los", "angel"}


def ocultar_datos_personales(texto: str, solicitud: Solicitud | None) -> str:
    """Quita el nombre y la identificación del cliente si el usuario los escribió en el chat."""
    if solicitud is None:
        return texto
    if solicitud.cliente_identificacion:
        # También con separadores: 12.345.678 o 12 345 678
        patron = r"[\s.\-]*".join(map(re.escape, solicitud.cliente_identificacion))
        texto = re.sub(rf"(?<![^\W_]){patron}(?![^\W_])", OMITIDO, texto, flags=re.IGNORECASE)
    nombres = {p for p in re.findall(r"\w+", normalizar(solicitud.cliente_nombre or "")) if len(p) > 2}
    nombres -= _PALABRAS_COMUNES
    texto = re.sub(r"\w+", lambda m: OMITIDO if normalizar(m[0]) in nombres else m[0], texto)
    return re.sub(rf"{re.escape(OMITIDO)}(\s+{re.escape(OMITIDO)})+", OMITIDO, texto)
