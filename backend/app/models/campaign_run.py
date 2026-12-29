import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class CampaignRun(Base):
    __tablename__ = "campaign_runs"

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "app_id"],
            ["apps.organization_id", "apps.id"],
            ondelete="RESTRICT",
            name="fk_campaign_runs_org_app",
        ),
        ForeignKeyConstraint(
            ["organization_id", "app_id", "campaign_id"],
            [
                "campaigns.organization_id",
                "campaigns.app_id",
                "campaigns.id",
            ],
            ondelete="RESTRICT",
            name="fk_campaign_runs_campaign",
        ),
        UniqueConstraint(
            "organization_id",
            "app_id",
            "id",
            name="uq_campaign_runs_org_app_id",
        ),
        UniqueConstraint(
            "campaign_id",
            "scheduled_for",
            name="uq_campaign_runs_campaign_scheduled_for",
        ),
        CheckConstraint(
            "status IN ('queued', 'processing', 'completed', "
            "'failed', 'cancelled')",
            name="ck_campaign_runs_status",
        ),
        CheckConstraint(
            "total_recipients >= 0",
            name="ck_campaign_runs_total_recipients",
        ),
        CheckConstraint(
            "processed_recipients >= 0",
            name="ck_campaign_runs_processed_recipients",
        ),
        CheckConstraint(
            "sent_count >= 0",
            name="ck_campaign_runs_sent_count",
        ),
        CheckConstraint(
            "delivered_count >= 0",
            name="ck_campaign_runs_delivered_count",
        ),
        CheckConstraint(
            "failed_count >= 0",
            name="ck_campaign_runs_failed_count",
        ),
        CheckConstraint(
            "skipped_count >= 0",
            name="ck_campaign_runs_skipped_count",
        ),
        Index(
            "ix_campaign_runs_app_status",
            "app_id",
            "status",
        ),
        Index(
            "ix_campaign_runs_campaign_created",
            "campaign_id",
            "created_at",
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

    campaign_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )

    scheduled_for: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    recipients_created_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="queued",
        server_default=text("'queued'"),
        nullable=False,
    )

    total_recipients: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default=text("0"),
        nullable=False,
    )

    processed_recipients: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default=text("0"),
        nullable=False,
    )

    sent_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default=text("0"),
        nullable=False,
    )

    delivered_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default=text("0"),
        nullable=False,
    )

    failed_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default=text("0"),
        nullable=False,
    )
    
    skipped_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default=text("0"),
        nullable=False,
    )

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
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
