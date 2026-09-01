"""Add ai_system_prompt_preamble to app_configs

Revision ID: 039
Revises: 038
Create Date: 2026-09-01

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '039'
down_revision: Union[str, None] = '038'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('app_configs', sa.Column('ai_system_prompt_preamble', sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column('app_configs', 'ai_system_prompt_preamble')
