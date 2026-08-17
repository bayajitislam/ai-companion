"""add_banned_ips_table

Revision ID: 013
Revises: 012
Create Date: 2026-08-16 23:10:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '013'
down_revision: Union[str, None] = '012'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'banned_ips',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('ip_address', sa.String(length=100), nullable=False),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_banned_ips_created_at'), 'banned_ips', ['created_at'], unique=False)
    op.create_index(op.f('ix_banned_ips_ip_address'), 'banned_ips', ['ip_address'], unique=True)


def downgrade() -> None:
    op.drop_index(op.f('ix_banned_ips_ip_address'), table_name='banned_ips')
    op.drop_index(op.f('ix_banned_ips_created_at'), table_name='banned_ips')
    op.drop_table('banned_ips')
