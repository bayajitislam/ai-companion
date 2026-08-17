"""add_version_control

Revision ID: 014
Revises: 013
Create Date: 2026-08-16 23:47:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '014'
down_revision: Union[str, None] = '013'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('app_configs', sa.Column('min_supported_version', sa.String(length=50), server_default='1.0.0', nullable=False))
    op.add_column('app_configs', sa.Column('latest_version', sa.String(length=50), server_default='1.0.0', nullable=False))
    op.add_column('app_configs', sa.Column('force_update_message', sa.Text(), server_default='A critical update is required to continue using the application.', nullable=True))
    op.add_column('app_configs', sa.Column('play_store_url', sa.String(length=500), server_default='https://play.google.com/store/apps/details?id=com.luma.ai', nullable=True))


def downgrade() -> None:
    op.drop_column('app_configs', 'play_store_url')
    op.drop_column('app_configs', 'force_update_message')
    op.drop_column('app_configs', 'latest_version')
    op.drop_column('app_configs', 'min_supported_version')
