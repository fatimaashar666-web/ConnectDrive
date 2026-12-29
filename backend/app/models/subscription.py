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
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Subscription(Base):
    __tablename__ = "subscriptions"

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "app_id", "contact_id"],
            [
                "contacts.organization_id",
                "contacts.app_id",
                "contacts.id",
            ],
            ondelete="RESTRICT",
            name="fk_subscriptions_contact",
        ),
        UniqueConstraint(
            "organization_id",
            "app_id",
            "contact_id",
            "channel",
            name="uq_subscriptions_contact_channel",
        ),
        CheckConstraint(
            "channel IN ('email', 'push', 'sms', 'in_app')",
            name="ck_subscriptions_channel",
        ),
        CheckConstraint(
            "status IN ('subscribed', 'unsubscribed')",
            name="ck_subscriptions_status",
        ),
        Index(
            "ix_subscriptions_app_channel_status",
            "app_id",
            "channel",
            "status",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4,
    )

    organization_id: Mapped[uuid.UUID] = mapped_column(
        nullable=False,
    )

    app_id: Mapped[uuid.UUID] = mapped_column(
        nullable=False,
    )

    contact_id: Mapped[uuid.UUID] = mapped_column(
        nullable=False,
    )

    channel: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="unsubscribed",
        server_default=text("'unsubscribed'"),
        nullable=False,
    )

    consent_source: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    consent_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    unsubscribed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    subscription_metadata: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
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
