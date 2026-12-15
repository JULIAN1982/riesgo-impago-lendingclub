"""Control de la limpieza diaria de la demostración

Revisión: 0006
Anterior: 0005
"""
import sqlalchemy as sa
from alembic import op

revision = '0006'
down_revision = '0005'
branch_labels = None
depends_on = None


def upgrade() -> None:
    tabla = op.create_table(
        'control_limpieza',
        sa.Column('id', sa.Integer(), autoincrement=False, nullable=False),
        sa.Column('dia', sa.Date(), nullable=True),
        sa.Column('casos', sa.JSON(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.bulk_insert(tabla, [{'id': 1, 'dia': None, 'casos': []}])


def downgrade() -> None:
    op.drop_table('control_limpieza')
