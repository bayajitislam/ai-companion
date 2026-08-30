"""Create ai_key_configs table and add free_ai_key_id, vip_ai_key_id to app_configs

Revision ID: 037
Revises: 036
Create Date: 2026-08-30

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '037'
down_revision: Union[str, None] = '036'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create ai_key_configs table
    op.create_table(
        'ai_key_configs',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('provider', sa.String(length=50), nullable=False, server_default='gemini'),
        sa.Column('model_name', sa.String(length=100), nullable=False, server_default='gemini-3.1-flash-lite'),
        sa.Column('encrypted_api_key', sa.Text(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('input_price_per_1m', sa.Float(), nullable=True),
        sa.Column('output_price_per_1m', sa.Float(), nullable=True),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text('now()'),
        ),
        sa.Column(
            'updated_at',
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text('now()'),
        ),
    )
    op.create_index('ix_ai_key_configs_provider', 'ai_key_configs', ['provider'])
    op.create_index('ix_ai_key_configs_is_active', 'ai_key_configs', ['is_active'])

    # 2. Add free_ai_key_id and vip_ai_key_id to app_configs
    op.add_column('app_configs', sa.Column('free_ai_key_id', sa.Integer(), nullable=True))
    op.add_column('app_configs', sa.Column('vip_ai_key_id', sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column('app_configs', 'vip_ai_key_id')
    op.drop_column('app_configs', 'free_ai_key_id')
    op.drop_index('ix_ai_key_configs_is_active', table_name='ai_key_configs')
    op.drop_index('ix_ai_key_configs_provider', table_name='ai_key_configs')
    op.drop_table('ai_key_configs')
