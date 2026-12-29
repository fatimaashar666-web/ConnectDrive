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


class Event(Base):
    __tablename__ = "events"

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "app_id"],
            ["apps.organization_id", "apps.id"],
            ondelete="RESTRICT",
            name="fk_events_organization_app",
        ),
        ForeignKeyConstraint(
            ["organization_id", "app_id", "contact_id"],
            [
                "contacts.organization_id",
                "contacts.app_id",
                "contacts.id",
            ],
            ondelete="RESTRICT",
            name="fk_events_contact",
        ),
        ForeignKeyConstraint(
            ["organization_id", "app_id", "event_definition_id"],
            [
                "event_definitions.organization_id",
                "event_definitions.app_id",
                "event_definitions.id",
            ],
            ondelete="RESTRICT",
            name="fk_events_event_definition",
        ),
        CheckConstraint(
            "source IN ('sdk', 'api', 'import', 'system')",
            name="ck_events_source",
        ),
        UniqueConstraint(
            "organization_id",
            "app_id",
            "id",
            name="uq_events_organization_app_id",
        ),
        Index(
            "ix_events_app_occurred_at",
            "app_id",
            "occurred_at",
        ),
        Index(
            "ix_events_contact_occurred_at",
            "contact_id",
            "occurred_at",
        ),
        Index(
            "ix_events_definition_occurred_at",
            "event_definition_id",
            "occurred_at",
        ),
        Index(
            "uq_events_app_idempotency_key",
            "app_id",
            "idempotency_key",
            unique=True,
            postgresql_where=text("idempotency_key IS NOT NULL"),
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

    contact_id: Mapped[uuid.UUID | None] = mapped_column(
        nullable=True,
    )

    event_definition_id: Mapped[uuid.UUID | None] = mapped_column(
        nullable=True,
    )

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    properties: Mapped[dict] = mapped_column(
        JSONB,
        default=dict,
        nullable=False,
    )

    source: Mapped[str] = mapped_column(
        String(20),
        default="api",
        server_default=text("'api'"),
        nullable=False,
    )

    idempotency_key: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
