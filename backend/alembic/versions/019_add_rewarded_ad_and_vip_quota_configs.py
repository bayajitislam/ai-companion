"""add_rewarded_ad_and_vip_quota_configs

Revision ID: 019
Revises: 018
Create Date: 2026-08-21 23:25:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '019'
down_revision: Union[str, None] = '018'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add new AppConfig columns for Rewarded Ads and VIP limits
    op.add_column('app_configs', sa.Column('rewarded_ad_bonus_messages', sa.Integer(), nullable=False, server_default='5'))
    op.add_column('app_configs', sa.Column('rewarded_ads_enabled', sa.Boolean(), nullable=False, server_default='1'))
    op.add_column('app_configs', sa.Column('vip_limits_enabled', sa.Boolean(), nullable=False, server_default='0'))
    op.add_column('app_configs', sa.Column('vip_daily_ai_limit', sa.Integer(), nullable=False, server_default='1000'))

    # Create user_daily_bonuses table
    op.create_table(
        'user_daily_bonuses',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('bonus_date', sa.Date(), nullable=False),
        sa.Column('bonus_messages', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'bonus_date', name='uq_user_daily_bonus_date')
    )
    op.create_index(op.f('ix_user_daily_bonuses_user_id'), 'user_daily_bonuses', ['user_id'], unique=False)
    op.create_index(op.f('ix_user_daily_bonuses_bonus_date'), 'user_daily_bonuses', ['bonus_date'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_user_daily_bonuses_bonus_date'), table_name='user_daily_bonuses')
    op.drop_index(op.f('ix_user_daily_bonuses_user_id'), table_name='user_daily_bonuses')
    op.drop_table('user_daily_bonuses')

    op.drop_column('app_configs', 'vip_daily_ai_limit')
    op.drop_column('app_configs', 'vip_limits_enabled')
    op.drop_column('app_configs', 'rewarded_ads_enabled')
    op.drop_column('app_configs', 'rewarded_ad_bonus_messages')
