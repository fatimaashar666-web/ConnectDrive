import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class CampaignRecipient(Base):
    __tablename__ = "campaign_recipients"

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "app_id"],
            ["apps.organization_id", "apps.id"],
            ondelete="RESTRICT",
            name="fk_campaign_recipients_org_app",
        ),
        ForeignKeyConstraint(
            ["organization_id", "app_id", "campaign_run_id"],
            [
                "campaign_runs.organization_id",
                "campaign_runs.app_id",
                "campaign_runs.id",
            ],
            ondelete="RESTRICT",
            name="fk_campaign_recipients_run",
        ),
        ForeignKeyConstraint(
            ["organization_id", "app_id", "contact_id"],
            [
                "contacts.organization_id",
                "contacts.app_id",
                "contacts.id",
            ],
            ondelete="RESTRICT",
            name="fk_campaign_recipients_contact",
        ),
        UniqueConstraint(
            "organization_id",
            "app_id",
            "id",
            name="uq_campaign_recipients_org_app_id",
        ),
        UniqueConstraint(
            "campaign_run_id",
            "contact_id",
            name="uq_campaign_recipients_run_contact",
        ),
        CheckConstraint(
            "status IN ('pending', 'queued', 'sending', 'sent', "
            "'delivered', 'failed', 'skipped')",
            name="ck_campaign_recipients_status",
        ),
        Index(
            "ix_campaign_recipients_run_status",
            "campaign_run_id",
            "status",
        ),
        Index(
            "ix_campaign_recipients_contact",
            "contact_id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )

    app_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )

    campaign_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )

    contact_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        server_default=text("'pending'"),
        nullable=False,
    )

    recipient_address: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    provider_message_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    error_message: Mapped[str | None] = mapped_column(
        String(1000),
        nullable=True,
    )

    queued_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    next_attempt_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    sent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    delivered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
