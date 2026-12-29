import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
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


class ContactIdentity(Base):
    __tablename__ = "contact_identities"

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "app_id", "contact_id"],
            [
                "contacts.organization_id",
                "contacts.app_id",
                "contacts.id",
            ],
            ondelete="RESTRICT",
            name="fk_contact_identities_contact",
        ),
        UniqueConstraint(
            "organization_id",
            "app_id",
            "channel",
            "normalized_identifier",
            name="uq_contact_identities_app_channel_identifier",
        ),
        CheckConstraint(
            "channel IN ('email', 'phone', 'web_push', 'external')",
            name="ck_contact_identities_channel",
        ),
        Index(
            "ix_contact_identities_contact_channel",
            "contact_id",
            "channel",
        ),
        Index(
            "uq_contact_identities_primary",
            "contact_id",
            "channel",
            unique=True,
            postgresql_where=text("is_primary = true"),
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

    identifier: Mapped[str] = mapped_column(
        String(1024),
        nullable=False,
    )

    normalized_identifier: Mapped[str] = mapped_column(
        String(1024),
        nullable=False,
    )

    is_primary: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("false"),
        nullable=False,
    )

    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("false"),
        nullable=False,
    )

    identity_metadata: Mapped[dict] = mapped_column(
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
