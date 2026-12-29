import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Segment(Base):
    __tablename__ = "segments"

    __table_args__ = (
            UniqueConstraint(
                "organization_id",
                "app_id",
                "id",
                name="uq_segments_org_app_id",
            ),
            UniqueConstraint(
                "organization_id",
                "app_id",
                "name",
                name="uq_segments_org_app_name",
            ),
            ForeignKeyConstraint(
                ["organization_id", "app_id"],
                ["apps.organization_id", "apps.id"],
                ondelete="RESTRICT",
                name="fk_segments_org_app",
            ),
            Index(
                "ix_segments_app_status",
                "app_id",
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

    segment_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="dynamic",
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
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

    