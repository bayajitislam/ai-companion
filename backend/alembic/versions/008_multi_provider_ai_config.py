"""multi_provider_ai_config

Revision ID: 008
Revises: 007
Create Date: 2026-08-16 22:31:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '008'
down_revision: Union[str, None] = '007'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # AppConfig Provider Vault & Model Router
    op.add_column('app_configs', sa.Column('gemini_api_key', sa.Text(), nullable=True))
    op.add_column('app_configs', sa.Column('openai_api_key', sa.Text(), nullable=True))
    op.add_column('app_configs', sa.Column('deepseek_api_key', sa.Text(), nullable=True))
    op.add_column('app_configs', sa.Column('openrouter_api_key', sa.Text(), nullable=True))
    op.add_column('app_configs', sa.Column('free_user_provider', sa.String(length=50), nullable=False, server_default='gemini'))
    op.add_column('app_configs', sa.Column('free_user_model', sa.String(length=100), nullable=False, server_default='gemini-2.5-flash'))
    op.add_column('app_configs', sa.Column('vip_user_provider', sa.String(length=50), nullable=False, server_default='gemini'))
    op.add_column('app_configs', sa.Column('vip_user_model', sa.String(length=100), nullable=False, server_default='gemini-2.5-flash'))

    # Message Granular Cost Analytics
    op.add_column('messages', sa.Column('input_tokens', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('messages', sa.Column('output_tokens', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('messages', sa.Column('model_used', sa.String(length=100), nullable=True))
    op.add_column('messages', sa.Column('cost_usd', sa.Float(), nullable=False, server_default='0.0'))


def downgrade() -> None:
    op.drop_column('messages', 'cost_usd')
    op.drop_column('messages', 'model_used')
    op.drop_column('messages', 'output_tokens')
    op.drop_column('messages', 'input_tokens')

    op.drop_column('app_configs', 'vip_user_model')
    op.drop_column('app_configs', 'vip_user_provider')
    op.drop_column('app_configs', 'free_user_model')
    op.drop_column('app_configs', 'free_user_provider')
    op.drop_column('app_configs', 'openrouter_api_key')
    op.drop_column('app_configs', 'deepseek_api_key')
    op.drop_column('app_configs', 'openai_api_key')
    op.drop_column('app_configs', 'gemini_api_key')
