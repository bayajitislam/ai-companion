"""add_kill_switch_and_idempotency

Revision ID: 011
Revises: 010
Create Date: 2026-08-16 22:58:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '011'
down_revision: Union[str, None] = '010'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('app_configs', sa.Column('ai_generation_enabled', sa.Boolean(), server_default='true', nullable=False))
    op.add_column('app_configs', sa.Column('global_daily_ai_limit', sa.Integer(), server_default='10000', nullable=False))
    op.add_column('messages', sa.Column('idempotency_key', sa.String(length=255), nullable=True))
    op.create_index(op.f('ix_messages_idempotency_key'), 'messages', ['idempotency_key'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_messages_idempotency_key'), table_name='messages')
    op.drop_column('messages', 'idempotency_key')
    op.drop_column('app_configs', 'global_daily_ai_limit')
    op.drop_column('app_configs', 'ai_generation_enabled')
