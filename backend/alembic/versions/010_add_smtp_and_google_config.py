"""add_smtp_and_google_config

Revision ID: 010
Revises: 009
Create Date: 2026-08-16 22:42:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '010'
down_revision: Union[str, None] = '009'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('app_configs', sa.Column('google_client_id', sa.Text(), nullable=True))
    op.add_column('app_configs', sa.Column('smtp_host', sa.String(length=255), nullable=True))
    op.add_column('app_configs', sa.Column('smtp_port', sa.Integer(), nullable=True))
    op.add_column('app_configs', sa.Column('smtp_user', sa.String(length=255), nullable=True))
    op.add_column('app_configs', sa.Column('smtp_password', sa.Text(), nullable=True))
    op.add_column('app_configs', sa.Column('smtp_from_email', sa.String(length=255), nullable=True))


def downgrade() -> None:
    op.drop_column('app_configs', 'smtp_from_email')
    op.drop_column('app_configs', 'smtp_password')
    op.drop_column('app_configs', 'smtp_user')
    op.drop_column('app_configs', 'smtp_port')
    op.drop_column('app_configs', 'smtp_host')
    op.drop_column('app_configs', 'google_client_id')
