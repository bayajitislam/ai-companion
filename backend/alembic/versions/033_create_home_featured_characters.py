"""create home_featured_characters table and add home_featured_characters_enabled to app_configs

Revision ID: 033
Revises: 032
Create Date: 2026-08-28

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '033'
down_revision: Union[str, None] = '032'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create home_featured_characters table
    op.create_table(
        'home_featured_characters',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('character_id', sa.UUID(), nullable=False),
        sa.Column('display_order', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.ForeignKeyConstraint(['character_id'], ['characters.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('character_id', name='uq_home_featured_characters_character_id'),
    )
    op.create_index('ix_home_featured_characters_character_id', 'home_featured_characters', ['character_id'])
    op.create_index('ix_home_featured_characters_display_order', 'home_featured_characters', ['display_order'])

    # 2. Add home_featured_characters_enabled to app_configs
    op.add_column(
        'app_configs',
        sa.Column(
            'home_featured_characters_enabled',
            sa.Boolean(),
            nullable=False,
            server_default=sa.text('true'),
        ),
    )


def downgrade() -> None:
    op.drop_column('app_configs', 'home_featured_characters_enabled')
    op.drop_index('ix_home_featured_characters_display_order', table_name='home_featured_characters')
    op.drop_index('ix_home_featured_characters_character_id', table_name='home_featured_characters')
    op.drop_table('home_featured_characters')
