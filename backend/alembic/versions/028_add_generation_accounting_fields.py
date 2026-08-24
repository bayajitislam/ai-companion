"""add generation accounting fields to messages table

Revision ID: 028
Revises: 027
Create Date: 2026-08-24

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '028'
down_revision: Union[str, None] = '027'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('messages', sa.Column('generation_id', sa.UUID(as_uuid=True), nullable=True))
    op.add_column('messages', sa.Column('provider', sa.String(length=50), nullable=True))
    op.add_column('messages', sa.Column('usage_source', sa.String(length=50), server_default='provider', nullable=True))
    op.add_column('messages', sa.Column('generation_status', sa.String(length=50), server_default='success', nullable=True))
    op.add_column('messages', sa.Column('input_price_per_1m', sa.Float(), nullable=True))
    op.add_column('messages', sa.Column('output_price_per_1m', sa.Float(), nullable=True))

    op.create_index(op.f('ix_messages_generation_id'), 'messages', ['generation_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_messages_generation_id'), table_name='messages')
    op.drop_column('messages', 'output_price_per_1m')
    op.drop_column('messages', 'input_price_per_1m')
    op.drop_column('messages', 'generation_status')
    op.drop_column('messages', 'usage_source')
    op.drop_column('messages', 'provider')
    op.drop_column('messages', 'generation_id')
