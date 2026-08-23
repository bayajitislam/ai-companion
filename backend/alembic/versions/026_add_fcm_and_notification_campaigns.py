"""add fcm fields and notification_campaigns table

Revision ID: 026
Revises: 025
Create Date: 2026-08-23

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '026'
down_revision: Union[str, None] = '025'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add FCM fields to users table
    op.add_column('users', sa.Column('fcm_token', sa.String(length=512), nullable=True))
    op.add_column('users', sa.Column('push_notifications_enabled', sa.Boolean(), server_default='true', nullable=False))

    # Create notification_campaigns table
    op.create_table(
        'notification_campaigns',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('body', sa.Text(), nullable=False),
        sa.Column('target_screen', sa.String(length=255), server_default='/chats', nullable=False),
        sa.Column('sent_count', sa.Integer(), server_default='0', nullable=False),
        sa.Column('click_count', sa.Integer(), server_default='0', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('notification_campaigns')
    op.drop_column('users', 'push_notifications_enabled')
    op.drop_column('users', 'fcm_token')
