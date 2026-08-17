"""add_system_error_logs_table

Revision ID: 015
Revises: 014
Create Date: 2026-08-17 01:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '015'
down_revision: Union[str, None] = '014'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'system_error_logs',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('error_type', sa.String(length=100), nullable=False),
        sa.Column('severity', sa.String(length=50), nullable=False),
        sa.Column('source', sa.String(length=100), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('user_email', sa.String(length=255), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_system_error_logs_created_at'), 'system_error_logs', ['created_at'], unique=False)
    op.create_index(op.f('ix_system_error_logs_error_type'), 'system_error_logs', ['error_type'], unique=False)
    op.create_index(op.f('ix_system_error_logs_severity'), 'system_error_logs', ['severity'], unique=False)
    op.create_index(op.f('ix_system_error_logs_source'), 'system_error_logs', ['source'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_system_error_logs_source'), table_name='system_error_logs')
    op.drop_index(op.f('ix_system_error_logs_severity'), table_name='system_error_logs')
    op.drop_index(op.f('ix_system_error_logs_error_type'), table_name='system_error_logs')
    op.drop_index(op.f('ix_system_error_logs_created_at'), table_name='system_error_logs')
    op.drop_table('system_error_logs')
