"""Add home recommendation settings and banner config columns to AppConfig

Revision ID: 035
Revises: 034
Create Date: 2026-08-28

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '035'
down_revision: Union[str, None] = '034'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Recommendation engine settings
    op.add_column(
        'app_configs',
        sa.Column(
            'home_recommendations_enabled',
            sa.Boolean(),
            nullable=False,
            server_default=sa.text('true'),
        ),
    )
    op.add_column(
        'app_configs',
        sa.Column(
            'home_exploration_pct',
            sa.Integer(),
            nullable=False,
            server_default=sa.text('20'),
        ),
    )
    op.add_column(
        'app_configs',
        sa.Column(
            'home_recently_shown_cooldown_hours',
            sa.Integer(),
            nullable=False,
            server_default=sa.text('24'),
        ),
    )

    # Global promotional banner master switch
    op.add_column(
        'app_configs',
        sa.Column(
            'promotional_banners_enabled',
            sa.Boolean(),
            nullable=False,
            server_default=sa.text('true'),
        ),
    )

    # Banner placement frequency (number of characters between each banner)
    op.add_column(
        'app_configs',
        sa.Column(
            'banner_placement_frequency',
            sa.Integer(),
            nullable=False,
            server_default=sa.text('4'),
        ),
    )


def downgrade() -> None:
    op.drop_column('app_configs', 'banner_placement_frequency')
    op.drop_column('app_configs', 'promotional_banners_enabled')
    op.drop_column('app_configs', 'home_recently_shown_cooldown_hours')
    op.drop_column('app_configs', 'home_exploration_pct')
    op.drop_column('app_configs', 'home_recommendations_enabled')
