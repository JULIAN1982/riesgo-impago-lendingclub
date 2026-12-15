"""Entorno de Alembic. Usa DATABASE_URL, o la conexión que pasen las pruebas."""
from alembic import context

from app import tablas  # noqa: F401  (registra las tablas en Base.metadata)
from app.base_datos import Base, obtener_motor


def _migrar(conexion) -> None:
    context.configure(connection=conexion, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


conexion_externa = context.config.attributes.get("connection")
if conexion_externa is not None:
    _migrar(conexion_externa)
else:
    with obtener_motor().connect() as conexion:
        _migrar(conexion)
