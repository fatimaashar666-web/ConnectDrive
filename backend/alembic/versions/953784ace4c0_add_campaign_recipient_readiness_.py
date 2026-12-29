"""add campaign recipient readiness timestamp

Revision ID: 953784ace4c0
Revises: 8a1d6f3c9b20
Create Date: 2026-12-08 14:27:13.507814

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '953784ace4c0'
down_revision: Union[str, Sequence[str], None] = '8a1d6f3c9b20'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "campaign_runs",
        sa.Column(
            "recipients_created_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column(
        "campaign_runs",
        "recipients_created_at",
    )