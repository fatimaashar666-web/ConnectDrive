"""add campaign schedule idempotency key"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "a81c2d7e9f10"
down_revision: Union[str, Sequence[str], None] = "3f82d4e79c15"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "campaign_runs",
        sa.Column("scheduled_for", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_unique_constraint(
        "uq_campaign_runs_campaign_scheduled_for",
        "campaign_runs",
        ["campaign_id", "scheduled_for"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_campaign_runs_campaign_scheduled_for",
        "campaign_runs",
        type_="unique",
    )
    op.drop_column("campaign_runs", "scheduled_for")
