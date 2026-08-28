"""create promotional_banners and banner_events tables

Revision ID: 034
Revises: 033
Create Date: 2026-08-28

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '034'
down_revision: Union[str, None] = '033'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create promotional_banners table
    op.create_table(
        'promotional_banners',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('media_url', sa.String(length=1024), nullable=False),
        sa.Column('media_type', sa.String(length=50), nullable=False, server_default='image'),
        sa.Column('destination_url', sa.String(length=1024), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('start_time', sa.DateTime(timezone=True), nullable=True),
        sa.Column('end_time', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_promotional_banners_is_active', 'promotional_banners', ['is_active'])
    op.create_index('ix_promotional_banners_start_time', 'promotional_banners', ['start_time'])
    op.create_index('ix_promotional_banners_end_time', 'promotional_banners', ['end_time'])

    # 2. Create banner_events table
    op.create_table(
        'banner_events',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('banner_id', sa.UUID(), nullable=False),
        sa.Column('event_type', sa.String(length=20), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=True),
        sa.Column('session_id', sa.String(length=64), nullable=True),
        sa.Column('ip_hash', sa.String(length=64), nullable=True),
        sa.Column('idempotency_key', sa.String(length=128), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['banner_id'], ['promotional_banners.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_banner_events_banner_id', 'banner_events', ['banner_id'])
    op.create_index('ix_banner_events_event_type', 'banner_events', ['event_type'])
    op.create_index('ix_banner_events_user_id', 'banner_events', ['user_id'])
    op.create_index('ix_banner_events_idempotency_key', 'banner_events', ['idempotency_key'])
    op.create_index('ix_banner_events_created_at', 'banner_events', ['created_at'])
    op.create_index(
        'ix_banner_events_banner_type_created',
        'banner_events',
        ['banner_id', 'event_type', 'created_at'],
    )


def downgrade() -> None:
    op.drop_index('ix_banner_events_banner_type_created', table_name='banner_events')
    op.drop_index('ix_banner_events_created_at', table_name='banner_events')
    op.drop_index('ix_banner_events_idempotency_key', table_name='banner_events')
    op.drop_index('ix_banner_events_user_id', table_name='banner_events')
    op.drop_index('ix_banner_events_event_type', table_name='banner_events')
    op.drop_index('ix_banner_events_banner_id', table_name='banner_events')
    op.drop_table('banner_events')

    op.drop_index('ix_promotional_banners_end_time', table_name='promotional_banners')
    op.drop_index('ix_promotional_banners_start_time', table_name='promotional_banners')
    op.drop_index('ix_promotional_banners_is_active', table_name='promotional_banners')
    op.drop_table('promotional_banners')
