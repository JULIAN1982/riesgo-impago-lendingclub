"""Sesiones de acceso e intentos fallidos

Revisión: 0005
Anterior: 0004
"""
import sqlalchemy as sa
from alembic import op

revision = '0005'
down_revision = '0004'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'sesiones_acceso',
        sa.Column('huella', sa.String(length=64), nullable=False),
        sa.Column('rol', sa.String(length=10), nullable=False),
        sa.Column('expira', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('huella'),
    )
    op.create_table(
        'intentos_fallidos',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('ambito', sa.String(length=20), nullable=False),
        sa.Column('origen', sa.String(length=45), nullable=False),
        sa.Column('fecha', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )


def downgrade() -> None:
    op.drop_table('intentos_fallidos')
    op.drop_table('sesiones_acceso')
