import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Campaign(Base):
    __tablename__ = "campaigns"

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "app_id"],
            ["apps.organization_id", "apps.id"],
            ondelete="RESTRICT",
            name="fk_campaigns_org_app",
        ),
        ForeignKeyConstraint(
            ["organization_id", "app_id", "template_id"],
            [
                "templates.organization_id",
                "templates.app_id",
                "templates.id",
            ],
            ondelete="RESTRICT",
            name="fk_campaigns_template",
        ),
        ForeignKeyConstraint(
            ["organization_id", "app_id", "segment_id"],
            [
                "segments.organization_id",
                "segments.app_id",
                "segments.id",
            ],
            ondelete="RESTRICT",
            name="fk_campaigns_segment",
        ),
        UniqueConstraint(
            "organization_id",
            "app_id",
            "id",
            name="uq_campaigns_org_app_id",
        ),
        UniqueConstraint(
            "organization_id",
            "app_id",
            "name",
            name="uq_campaigns_org_app_name",
        ),
        CheckConstraint(
            "channel IN ('email', 'push', 'sms', 'in_app')",
            name="ck_campaigns_channel",
        ),
        CheckConstraint(
            "status IN ('draft', 'scheduled', 'running', "
            "'paused', 'completed', 'cancelled', 'failed')",
            name="ck_campaigns_status",
        ),
        Index(
            "ix_campaigns_app_status",
            "app_id",
            "status",
        ),
        Index(
            "ix_campaigns_app_scheduled_at",
            "app_id",
            "scheduled_at",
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

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    channel: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    template_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )

    segment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="draft",
        server_default=text("'draft'"),
        nullable=False,
    )

    scheduled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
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
