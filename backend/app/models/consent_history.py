
import uuid
from datetime import datetime
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ConsentHistory(Base):
    __tablename__ = "consent_history"

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "app_id", "contact_id"],
            [
                "contacts.organization_id",
                "contacts.app_id",
                "contacts.id",
            ],
            ondelete="RESTRICT",
            name="fk_consent_history_contact",
        ),
        CheckConstraint(
            "channel IN ('email', 'push', 'sms', 'in_app')",
            name="ck_consent_history_channel",
        ),
        CheckConstraint(
            "action IN ('granted', 'withdrawn')",
            name="ck_consent_history_action",
        ),
        Index(
            "ix_consent_history_contact_channel_created",
            "organization_id",
            "app_id",
            "contact_id",
            "channel",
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

    contact_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )

    channel: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    action: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    consent_source: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    metadata_json: Mapped[dict] = mapped_column(
        "metadata",
        JSONB,
        nullable=False,
        default=dict,
        server_default="{}",
    )
    
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
