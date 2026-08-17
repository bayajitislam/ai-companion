"""add_guest_and_monetization_tables

Revision ID: 016
Revises: 015
Create Date: 2026-08-17 02:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '016'
down_revision: Union[str, None] = '015'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create guest_sessions table
    op.create_table(
        'guest_sessions',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('guest_token_hash', sa.String(length=255), nullable=False),
        sa.Column('ai_replies_used', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('first_character_id', sa.UUID(), nullable=True),
        sa.Column('converted_user_id', sa.UUID(), nullable=True),
        sa.Column('converted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('last_seen_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['converted_user_id'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['first_character_id'], ['characters.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_guest_sessions_converted_user_id'), 'guest_sessions', ['converted_user_id'], unique=False)
    op.create_index(op.f('ix_guest_sessions_first_character_id'), 'guest_sessions', ['first_character_id'], unique=False)
    op.create_index(op.f('ix_guest_sessions_guest_token_hash'), 'guest_sessions', ['guest_token_hash'], unique=True)

    # 2. Create analytics_events table
    op.create_table(
        'analytics_events',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('event_name', sa.String(length=100), nullable=False),
        sa.Column('guest_session_id', sa.UUID(), nullable=True),
        sa.Column('user_id', sa.UUID(), nullable=True),
        sa.Column('character_id', sa.UUID(), nullable=True),
        sa.Column('metadata_json', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['character_id'], ['characters.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['guest_session_id'], ['guest_sessions.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_analytics_events_character_id'), 'analytics_events', ['character_id'], unique=False)
    op.create_index(op.f('ix_analytics_events_created_at'), 'analytics_events', ['created_at'], unique=False)
    op.create_index(op.f('ix_analytics_events_event_name'), 'analytics_events', ['event_name'], unique=False)
    op.create_index(op.f('ix_analytics_events_guest_session_id'), 'analytics_events', ['guest_session_id'], unique=False)
    op.create_index(op.f('ix_analytics_events_user_id'), 'analytics_events', ['user_id'], unique=False)

    # 3. Add fields to characters table
    op.add_column('characters', sa.Column('access_level', sa.String(length=50), nullable=False, server_default='FREE'))
    op.add_column('characters', sa.Column('is_featured', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('characters', sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'))
    op.create_index(op.f('ix_characters_access_level'), 'characters', ['access_level'], unique=False)
    op.create_index(op.f('ix_characters_is_active'), 'characters', ['is_active'], unique=False)
    op.create_index(op.f('ix_characters_is_featured'), 'characters', ['is_featured'], unique=False)

    # 4. Add fields to users table
    op.add_column('users', sa.Column('signup_guest_session_id', sa.UUID(), nullable=True))
    op.create_index(op.f('ix_users_signup_guest_session_id'), 'users', ['signup_guest_session_id'], unique=False)
    op.create_foreign_key('fk_users_signup_guest_session_id', 'users', 'guest_sessions', ['signup_guest_session_id'], ['id'], ondelete='SET NULL')

    # 5. Add fields to app_configs table
    op.add_column('app_configs', sa.Column('guest_experience_enabled', sa.Boolean(), nullable=False, server_default='true'))
    op.add_column('app_configs', sa.Column('guest_ai_replies_limit', sa.Integer(), nullable=False, server_default='1'))
    op.add_column('app_configs', sa.Column('interstitial_ad_frequency', sa.Integer(), nullable=False, server_default='10'))


def downgrade() -> None:
    op.drop_column('app_configs', 'interstitial_ad_frequency')
    op.drop_column('app_configs', 'guest_ai_replies_limit')
    op.drop_column('app_configs', 'guest_experience_enabled')

    op.drop_constraint('fk_users_signup_guest_session_id', 'users', type_='foreignkey')
    op.drop_index(op.f('ix_users_signup_guest_session_id'), table_name='users')
    op.drop_column('users', 'signup_guest_session_id')

    op.drop_index(op.f('ix_characters_is_featured'), table_name='characters')
    op.drop_index(op.f('ix_characters_is_active'), table_name='characters')
    op.drop_index(op.f('ix_characters_access_level'), table_name='characters')
    op.drop_column('characters', 'is_active')
    op.drop_column('characters', 'is_featured')
    op.drop_column('characters', 'access_level')

    op.drop_index(op.f('ix_analytics_events_user_id'), table_name='analytics_events')
    op.drop_index(op.f('ix_analytics_events_guest_session_id'), table_name='analytics_events')
    op.drop_index(op.f('ix_analytics_events_event_name'), table_name='analytics_events')
    op.drop_index(op.f('ix_analytics_events_created_at'), table_name='analytics_events')
    op.drop_index(op.f('ix_analytics_events_character_id'), table_name='analytics_events')
    op.drop_table('analytics_events')

    op.drop_index(op.f('ix_guest_sessions_guest_token_hash'), table_name='guest_sessions')
    op.drop_index(op.f('ix_guest_sessions_first_character_id'), table_name='guest_sessions')
    op.drop_index(op.f('ix_guest_sessions_converted_user_id'), table_name='guest_sessions')
    op.drop_table('guest_sessions')
