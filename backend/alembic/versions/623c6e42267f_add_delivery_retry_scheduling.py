"""add delivery retry scheduling

Revision ID: 623c6e42267f
Revises: c0ae96ebd7bf
Create Date: 2026-12-08 11:40:59.529277

"""
from alembic import op
import sqlalchemy as sa


revision = "8a1d6f3c9b20"
down_revision = "c0ae96ebd7bf"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "campaign_recipients",
        sa.Column(
            "next_attempt_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )

    op.add_column(
        "delivery_attempts",
        sa.Column(
            "next_retry_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("delivery_attempts", "next_retry_at")
    op.drop_column("campaign_recipients", "next_attempt_at")
