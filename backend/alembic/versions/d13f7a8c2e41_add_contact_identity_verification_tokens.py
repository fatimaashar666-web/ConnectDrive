"""add contact identity verification tokens

Revision ID: d13f7a8c2e41
Revises: c0ae96ebd7bf
Create Date: 2026-12-21

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d13f7a8c2e41"
down_revision: Union[str, Sequence[str], None] = (
    "b7c49e21ad30",
    "c0ae96ebd7bf",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "contact_identity_verification_tokens",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("identity_id", sa.Uuid(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["identity_id"],
            ["contact_identities.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token_hash"),
    )
    op.create_index(
        op.f("ix_contact_identity_verification_tokens_identity_id"),
        "contact_identity_verification_tokens",
        ["identity_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_contact_identity_verification_tokens_identity_id"),
        table_name="contact_identity_verification_tokens",
    )
    op.drop_table("contact_identity_verification_tokens")
