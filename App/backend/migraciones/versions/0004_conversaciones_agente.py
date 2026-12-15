"""Conversaciones con ÁNGEL

Revisión: 0004
Anterior: 0003
"""
import sqlalchemy as sa
from alembic import op

revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'conversaciones_agente',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('conversacion_id', sa.String(length=36), nullable=False),
        sa.Column('solicitud_id', sa.Integer(), nullable=True),
        sa.Column('rol', sa.String(length=10), nullable=False),
        sa.Column('contenido', sa.UnicodeText(), nullable=False),
        sa.Column('fecha', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['solicitud_id'], ['solicitudes.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    for columna in ('conversacion_id', 'solicitud_id', 'fecha'):
        op.create_index(op.f(f'ix_conversaciones_agente_{columna}'), 'conversaciones_agente', [columna])


def downgrade() -> None:
    op.drop_table('conversaciones_agente')
