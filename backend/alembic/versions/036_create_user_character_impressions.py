"""Create user_character_impressions table for recommendation recency suppression

Revision ID: 036
Revises: 035
Create Date: 2026-08-28

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '036'
down_revision: Union[str, None] = '035'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'user_character_impressions',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('character_id', sa.UUID(), nullable=False),
        sa.Column(
            'last_seen_at',
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text('now()'),
        ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['character_id'], ['characters.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'character_id', name='uq_user_character_impression'),
    )
    op.create_index('ix_uci_user_id', 'user_character_impressions', ['user_id'])
    op.create_index('ix_uci_last_seen_at', 'user_character_impressions', ['last_seen_at'])


def downgrade() -> None:
    op.drop_index('ix_uci_last_seen_at', table_name='user_character_impressions')
    op.drop_index('ix_uci_user_id', table_name='user_character_impressions')
    op.drop_table('user_character_impressions')
