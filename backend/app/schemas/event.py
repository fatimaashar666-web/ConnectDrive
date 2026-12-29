
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


EventSource = Literal["sdk", "api", "import", "system"]


class EventCreate(BaseModel):
    contact_id: UUID | None = None
    event_definition_id: UUID | None = None

    name: str = Field(min_length=1, max_length=150)
    properties: dict = Field(default_factory=dict)

    source: EventSource = "api"
    idempotency_key: str | None = Field(default=None, max_length=255)

    occurred_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    app_id: UUID
    contact_id: UUID | None
    contact_full_name: str | None = None
    event_definition_id: UUID | None
    name: str
    properties: dict
    source: str
    idempotency_key: str | None
    occurred_at: datetime
    received_at: datetime


class EventListFilters(BaseModel):
    contact_id: UUID | None = None
    event_definition_id: UUID | None = None
    name: str | None = Field(default=None, min_length=1, max_length=150)
    occurred_after: datetime | None = None
    occurred_before: datetime | None = None

    @model_validator(mode="after")
    def validate_date_range(self):
        if (
            self.occurred_after is not None
            and self.occurred_before is not None
            and self.occurred_after > self.occurred_before
        ):
            raise ValueError(
                "occurred_after must be earlier than occurred_before."
            )

        return self
