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
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Template(Base):
    __tablename__ = "templates"

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "app_id"],
            ["apps.organization_id", "apps.id"],
            ondelete="RESTRICT",
            name="fk_templates_org_app",
        ),
        UniqueConstraint(
            "organization_id",
            "app_id",
            "id",
            name="uq_templates_org_app_id",
        ),
        UniqueConstraint(
            "organization_id",
            "app_id",
            "name",
            name="uq_templates_org_app_name",
        ),
        CheckConstraint(
            "channel IN ('email', 'push', 'sms', 'in_app')",
            name="ck_templates_channel",
        ),
        CheckConstraint(
            "status IN ('draft', 'active', 'archived')",
            name="ck_templates_status",
        ),
        CheckConstraint(
            "jsonb_typeof(content) = 'object'",
            name="ck_templates_content_object",
        ),
        Index(
            "ix_templates_app_channel_status",
            "app_id",
            "channel",
            "status",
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

    subject: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    content: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        server_default=text("'{}'::jsonb"),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="draft",
        server_default=text("'draft'"),
        nullable=False,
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
