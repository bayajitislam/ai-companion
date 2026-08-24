"""add character approval status soft delete and analytics fields

Revision ID: 027
Revises: 026
Create Date: 2026-08-24

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '027'
down_revision: Union[str, None] = '026'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('characters', sa.Column('approval_status', sa.String(length=50), server_default='approved', nullable=False))
    op.add_column('characters', sa.Column('rejection_reason', sa.Text(), nullable=True))
    op.add_column('characters', sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False))
    op.add_column('characters', sa.Column('total_time_spent_seconds', sa.Integer(), server_default='0', nullable=False))
    
    op.create_index(op.f('ix_characters_approval_status'), 'characters', ['approval_status'], unique=False)
    op.create_index(op.f('ix_characters_is_deleted'), 'characters', ['is_deleted'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_characters_is_deleted'), table_name='characters')
    op.drop_index(op.f('ix_characters_approval_status'), table_name='characters')
    op.drop_column('characters', 'total_time_spent_seconds')
    op.drop_column('characters', 'is_deleted')
    op.drop_column('characters', 'rejection_reason')
    op.drop_column('characters', 'approval_status')
