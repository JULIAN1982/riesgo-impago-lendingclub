"""Texto para buscar sin importar mayúsculas ni tildes."""
import unicodedata


def normalizar(texto: str) -> str:
    """"  José  ÑÁÑEZ " -> "jose nanez"."""
    letras = unicodedata.normalize("NFD", texto.lower())
    sin_tildes = "".join(c for c in letras if not unicodedata.combining(c))
    return " ".join(unicodedata.normalize("NFC", sin_tildes).split())
