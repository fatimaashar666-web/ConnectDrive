import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SegmentRule(Base):
    __tablename__ = "segment_rules"

    __table_args__ = (
            ForeignKeyConstraint(
                ["organization_id", "app_id", "segment_id"],
                [
                    "segments.organization_id",
                    "segments.app_id",
                    "segments.id",
                ],
                ondelete="CASCADE",
                name="fk_segment_rules_segment",
            ),
            UniqueConstraint(
                "organization_id",
                "app_id",
                "id",
                name="uq_segment_rules_org_app_id",
            ),
            Index(
                "ix_segment_rules_segment",
                "segment_id",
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

    segment_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )

    field: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    operator: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    value: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
    )

    logical_group: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    position: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    