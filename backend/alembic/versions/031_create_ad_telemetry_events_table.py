"""create ad telemetry events table

Revision ID: 031
Revises: 030
Create Date: 2026-08-28

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '031'
down_revision: Union[str, None] = '030'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'ad_telemetry_events',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('ad_type', sa.String(length=50), nullable=False),
        sa.Column('event_type', sa.String(length=50), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=True),
        sa.Column('guest_session_id', sa.UUID(), nullable=True),
        sa.Column('user_tier', sa.String(length=20), nullable=False, server_default='FREE'),
        sa.Column('country_code', sa.String(length=10), nullable=True),
        sa.Column('placement', sa.String(length=100), nullable=True),
        sa.Column('ad_unit_id', sa.String(length=255), nullable=True),
        sa.Column('error_code', sa.String(length=100), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('metadata_json', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['guest_session_id'], ['guest_sessions.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_ad_telemetry_events_ad_type'), 'ad_telemetry_events', ['ad_type'], unique=False)
    op.create_index(op.f('ix_ad_telemetry_events_event_type'), 'ad_telemetry_events', ['event_type'], unique=False)
    op.create_index(op.f('ix_ad_telemetry_events_user_id'), 'ad_telemetry_events', ['user_id'], unique=False)
    op.create_index(op.f('ix_ad_telemetry_events_guest_session_id'), 'ad_telemetry_events', ['guest_session_id'], unique=False)
    op.create_index(op.f('ix_ad_telemetry_events_created_at'), 'ad_telemetry_events', ['created_at'], unique=False)
    op.create_index('ix_ad_telemetry_created_at_type', 'ad_telemetry_events', ['created_at', 'ad_type'], unique=False)
    op.create_index('ix_ad_telemetry_created_at_event', 'ad_telemetry_events', ['created_at', 'event_type'], unique=False)
    op.create_index('ix_ad_telemetry_country_code', 'ad_telemetry_events', ['country_code'], unique=False)
    op.create_index('ix_ad_telemetry_user_tier', 'ad_telemetry_events', ['user_tier'], unique=False)


def downgrade() -> None:
    op.drop_index('ix_ad_telemetry_user_tier', table_name='ad_telemetry_events')
    op.drop_index('ix_ad_telemetry_country_code', table_name='ad_telemetry_events')
    op.drop_index('ix_ad_telemetry_created_at_event', table_name='ad_telemetry_events')
    op.drop_index('ix_ad_telemetry_created_at_type', table_name='ad_telemetry_events')
    op.drop_index(op.f('ix_ad_telemetry_events_created_at'), table_name='ad_telemetry_events')
    op.drop_index(op.f('ix_ad_telemetry_events_guest_session_id'), table_name='ad_telemetry_events')
    op.drop_index(op.f('ix_ad_telemetry_events_user_id'), table_name='ad_telemetry_events')
    op.drop_index(op.f('ix_ad_telemetry_events_event_type'), table_name='ad_telemetry_events')
    op.drop_index(op.f('ix_ad_telemetry_events_ad_type'), table_name='ad_telemetry_events')
    op.drop_table('ad_telemetry_events')
