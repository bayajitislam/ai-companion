"""add user streak fields current_streak_days and last_active_date

Revision ID: 024
Revises: 023
Create Date: 2026-08-23

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '024'
down_revision: Union[str, None] = '023'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('users', sa.Column('current_streak_days', sa.Integer(), server_default='1', nullable=False))
    op.add_column('users', sa.Column('last_active_date', sa.Date(), nullable=True))


def downgrade() -> None:
    op.drop_column('users', 'last_active_date')
    op.drop_column('users', 'current_streak_days')
