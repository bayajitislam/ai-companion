"""add_device_uuid_and_premium_until

Revision ID: 020
Revises: 019
Create Date: 2026-08-22 13:10:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '020'
down_revision: Union[str, None] = '019'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add device_uuid column to guest_sessions table
    op.add_column('guest_sessions', sa.Column('device_uuid', sa.String(length=255), nullable=True))
    op.create_index(op.f('ix_guest_sessions_device_uuid'), 'guest_sessions', ['device_uuid'], unique=False)

    # Add premium_until column to users table
    op.add_column('users', sa.Column('premium_until', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column('users', 'premium_until')
    op.drop_index(op.f('ix_guest_sessions_device_uuid'), table_name='guest_sessions')
    op.drop_column('guest_sessions', 'device_uuid')
