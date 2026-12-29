import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime,
    ForeignKeyConstraint,
    Index,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ContactTag(Base):
    __tablename__ = "contact_tags"

    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "app_id", "contact_id"],
            [
                "contacts.organization_id",
                "contacts.app_id",
                "contacts.id",
            ],
            ondelete="RESTRICT",
            name="fk_contact_tags_contact",
        ),
        ForeignKeyConstraint(
            ["organization_id", "app_id", "tag_id"],
            [
                "tags.organization_id",
                "tags.app_id",
                "tags.id",
            ],
            ondelete="RESTRICT",
            name="fk_contact_tags_tag",
        ),
        UniqueConstraint(
            "organization_id",
            "app_id",
            "contact_id",
            "tag_id",
            name="uq_contact_tags_contact_tag",
        ),
        Index(
            "ix_contact_tags_tag_id",
            "tag_id",
        )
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

    tag_id: Mapped[uuid.UUID] = mapped_column(
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
