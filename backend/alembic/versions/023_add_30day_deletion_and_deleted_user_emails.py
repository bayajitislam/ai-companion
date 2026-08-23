"""add 30day deletion grace period and deleted_user_emails table

Revision ID: 023
Revises: 022
Create Date: 2026-08-23

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '023'
down_revision: Union[str, None] = '022'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add deletion_scheduled_at to users table
    op.add_column('users', sa.Column('deletion_scheduled_at', sa.DateTime(timezone=True), nullable=True))
    op.create_index(op.f('ix_users_deletion_scheduled_at'), 'users', ['deletion_scheduled_at'], unique=False)

    # 2. Create deleted_user_emails table
    op.create_table(
        'deleted_user_emails',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('original_user_id', sa.UUID(), nullable=True),
        sa.Column('deletion_requested_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('permanently_deleted_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_deleted_user_emails_email'), 'deleted_user_emails', ['email'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_deleted_user_emails_email'), table_name='deleted_user_emails')
    op.drop_table('deleted_user_emails')
    op.drop_index(op.f('ix_users_deletion_scheduled_at'), table_name='users')
    op.drop_column('users', 'deletion_scheduled_at')
