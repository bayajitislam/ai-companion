"""add created_at indexes to messages and analytics_events tables

Revision ID: 029
Revises: 028
Create Date: 2026-08-27

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '029'
down_revision: Union[str, None] = '028'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index(
        "ix_messages_created_at",
        "messages",
        ["created_at"],
        unique=False,
    )
    op.create_index(
        "ix_analytics_events_created_at_event",
        "analytics_events",
        ["created_at", "event_name"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_analytics_events_created_at_event", table_name="analytics_events")
    op.drop_index("ix_messages_created_at", table_name="messages")
