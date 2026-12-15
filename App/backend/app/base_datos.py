"""Conexión a la base de datos. Solo depende de la variable de entorno DATABASE_URL."""
import os
import re
from collections.abc import Iterator
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


class Base(DeclarativeBase):
    pass


@lru_cache(maxsize=1)
def obtener_motor() -> Engine:
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise RuntimeError("Falta la variable de entorno DATABASE_URL (ver .env.example).")
    # Neon y Render entregan postgresql:// o postgres://; aquí se indica la librería que lo abre
    url = re.sub(r"^postgres(ql)?://", "postgresql+psycopg://", url.strip())
    # hide_parameters: un error de la base no escribe nombres ni identificaciones en el registro
    return create_engine(url, pool_pre_ping=True, hide_parameters=True)


def obtener_sesion() -> Iterator[Session]:
    with Session(obtener_motor()) as sesion:
        yield sesion
