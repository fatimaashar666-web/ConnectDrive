"""limit messaging channels to supported ConnectDrive channels

Revision ID: 7c4a9b2e6d10
Revises: d13f7a8c2e41
Create Date: 2026-12-28

"""

from typing import Sequence, Union

from alembic import op


revision: str = "7c4a9b2e6d10"
down_revision: Union[str, Sequence[str], None] = "d13f7a8c2e41"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    channel_checks = (
        ("campaigns", "ck_campaigns_channel", ("email", "push", "sms", "in_app")),
        ("templates", "ck_templates_channel", ("email", "push", "sms", "in_app")),
        ("subscriptions", "ck_subscriptions_channel", ("email", "push", "sms", "in_app")),
        ("consent_history", "ck_consent_history_channel", ("email", "push", "sms", "in_app")),
    )
    for table_name, constraint_name, channels in channel_checks:
        allowed = ", ".join(f"'{channel}'" for channel in channels)
        op.drop_constraint(constraint_name, table_name, type_="check")
        op.create_check_constraint(
            constraint_name,
            table_name,
            f"channel IN ({allowed})",
        )

    op.drop_constraint("ck_contact_identities_channel", "contact_identities", type_="check")
    op.create_check_constraint(
        "ck_contact_identities_channel",
        "contact_identities",
        "channel IN ('email', 'phone', 'web_push', 'external')",
    )


def downgrade() -> None:
    channel_checks = (
        ("campaigns", "ck_campaigns_channel"),
        ("templates", "ck_templates_channel"),
        ("subscriptions", "ck_subscriptions_channel"),
        ("consent_history", "ck_consent_history_channel"),
    )
    for table_name, constraint_name in channel_checks:
        op.drop_constraint(constraint_name, table_name, type_="check")
        op.create_check_constraint(
            constraint_name,
            table_name,
            "channel IN ('email', 'push', 'sms', 'rcs', 'in_app')",
        )

    op.drop_constraint("ck_contact_identities_channel", "contact_identities", type_="check")
    op.create_check_constraint(
        "ck_contact_identities_channel",
        "contact_identities",
        "channel IN ('email', 'phone', 'web_push', 'mobile_push', 'external')",
    )
