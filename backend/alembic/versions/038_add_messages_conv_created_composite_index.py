"""Add composite index on messages(conversation_id, created_at)

Revision ID: 038
Revises: 037
Create Date: 2026-08-30

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '038'
down_revision: Union[str, None] = '037'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create composite index on (conversation_id, created_at) for fast message history retrieval
    op.create_index(
        'ix_messages_conv_created',
        'messages',
        ['conversation_id', 'created_at'],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index('ix_messages_conv_created', table_name='messages')
