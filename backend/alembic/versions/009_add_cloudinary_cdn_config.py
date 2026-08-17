"""add_cloudinary_cdn_config

Revision ID: 009
Revises: 008
Create Date: 2026-08-16 22:38:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '009'
down_revision: Union[str, None] = '008'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('app_configs', sa.Column('cloudinary_cloud_name', sa.String(length=255), nullable=True))
    op.add_column('app_configs', sa.Column('cloudinary_api_key', sa.String(length=255), nullable=True))
    op.add_column('app_configs', sa.Column('cloudinary_api_secret', sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column('app_configs', 'cloudinary_api_secret')
    op.drop_column('app_configs', 'cloudinary_api_key')
    op.drop_column('app_configs', 'cloudinary_cloud_name')
