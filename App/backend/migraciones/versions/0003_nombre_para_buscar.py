"""Nombre del cliente en minúsculas y sin tildes, para buscar

Revisión: 0003
Anterior: 0002
"""
import unicodedata

import sqlalchemy as sa
from alembic import op

revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def _normalizar(texto: str) -> str:
    # Copia de app.servicios.texto: una migración no debe cambiar si cambia la aplicación
    letras = unicodedata.normalize("NFD", texto.lower())
    sin_tildes = "".join(c for c in letras if not unicodedata.combining(c))
    return " ".join(unicodedata.normalize("NFC", sin_tildes).split())


def upgrade() -> None:
    op.add_column('solicitudes', sa.Column('cliente_nombre_busqueda', sa.Unicode(length=200), nullable=True))

    # Llena la columna en las solicitudes que ya tienen nombre
    tabla = sa.table(
        'solicitudes',
        sa.column('id', sa.Integer()),
        sa.column('cliente_nombre', sa.Unicode(100)),
        sa.column('cliente_nombre_busqueda', sa.Unicode(200)),
    )
    conexion = op.get_bind()
    filas = conexion.execute(sa.select(tabla.c.id, tabla.c.cliente_nombre).where(tabla.c.cliente_nombre.is_not(None))).all()
    for id_, nombre in filas:
        conexion.execute(tabla.update().where(tabla.c.id == id_).values(cliente_nombre_busqueda=_normalizar(nombre)))


def downgrade() -> None:
    op.drop_column('solicitudes', 'cliente_nombre_busqueda')
