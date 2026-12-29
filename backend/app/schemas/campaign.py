
import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


CampaignChannel = Literal[
    "email",
    "push",
    "sms",
    "in_app",
]

CampaignStatus = Literal[
    "draft",
    "scheduled",
    "running",
    "paused",
    "completed",
    "cancelled",
    "failed",
]


class CampaignCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    channel: CampaignChannel
    template_id: uuid.UUID | None = None
    segment_id: uuid.UUID | None = None
    scheduled_at: datetime | None = None


class CampaignUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    template_id: uuid.UUID | None = None
    segment_id: uuid.UUID | None = None
    scheduled_at: datetime | None = None
    status: CampaignStatus | None = None

    @model_validator(mode="after")
    def validate_non_nullable_fields(self):
        for field in ("name", "status"):
            if (
                field in self.model_fields_set
                and getattr(self, field) is None
            ):
                raise ValueError(f"{field} cannot be null.")

        return self


class CampaignResponse(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    app_id: uuid.UUID
    name: str
    description: str | None
    channel: CampaignChannel
    template_id: uuid.UUID | None
    segment_id: uuid.UUID | None
    status: CampaignStatus
    scheduled_at: datetime | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
