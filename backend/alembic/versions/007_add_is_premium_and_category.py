"""add_is_premium_and_category

Revision ID: 007
Revises: 006
Create Date: 2026-08-16 22:24:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '007'
down_revision: Union[str, None] = '006'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('users', sa.Column('is_premium', sa.Boolean(), nullable=False, server_default=sa.text('false')))
    op.add_column('characters', sa.Column('category', sa.String(length=50), nullable=False, server_default='General'))
    op.create_index(op.f('ix_characters_category'), 'characters', ['category'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_characters_category'), table_name='characters')
    op.drop_column('characters', 'category')
    op.drop_column('users', 'is_premium')
