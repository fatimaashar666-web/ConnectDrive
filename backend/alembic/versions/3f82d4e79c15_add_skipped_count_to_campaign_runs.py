
"""add skipped count to campaign runs

Revision ID: 3f82d4e79c15
Revises: db7a7d534dbb
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "3f82d4e79c15"
down_revision: Union[str, Sequence[str], None] = "db7a7d534dbb"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "campaign_runs",
        sa.Column(
            "skipped_count",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
    )

    op.create_check_constraint(
        "ck_campaign_runs_skipped_count",
        "campaign_runs",
        "skipped_count >= 0",
    )


def downgrade() -> None:
    op.drop_constraint(
        "ck_campaign_runs_skipped_count",
        "campaign_runs",
        type_="check",
    )

    op.drop_column(
        "campaign_runs",
        "skipped_count",
    )
