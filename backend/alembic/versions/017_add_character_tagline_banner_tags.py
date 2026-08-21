"""add_character_tagline_banner_tags

Revision ID: 017
Revises: 016
Create Date: 2026-08-21 23:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '017'
down_revision: Union[str, None] = '016'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('characters', sa.Column('tagline', sa.Text(), nullable=True))
    op.add_column('characters', sa.Column('banner_url', sa.String(length=512), nullable=True))
    op.add_column('characters', sa.Column('personality_tags', sa.Text(), nullable=True))
    op.add_column('characters', sa.Column('relationship_status', sa.String(length=100), nullable=True))


def downgrade() -> None:
    op.drop_column('characters', 'relationship_status')
    op.drop_column('characters', 'personality_tags')
    op.drop_column('characters', 'banner_url')
    op.drop_column('characters', 'tagline')
