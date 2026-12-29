
import uuid
from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


TemplateChannel = Literal[
    "email",
    "push",
    "sms",
    "in_app",
]

TemplateStatus = Literal[
    "draft",
    "active",
    "archived",
]


class TemplateCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    channel: TemplateChannel
    subject: str | None = Field(default=None, max_length=255)
    content: dict = Field(default_factory=dict)


class TemplateUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    subject: str | None = Field(default=None, max_length=255)
    content: dict | None = None
    status: TemplateStatus | None = None

    @model_validator(mode="after")
    def validate_non_nullable_fields(self):
        for field in ("name", "content", "status"):
            if (
                field in self.model_fields_set
                and getattr(self, field) is None
            ):
                raise ValueError(f"{field} cannot be null.")

        return self


class TemplateResponse(BaseModel):
    id: uuid.UUID
    organization_id: uuid.UUID
    app_id: uuid.UUID
    name: str
    description: str | None
    channel: TemplateChannel
    subject: str | None
    content: dict
    status: TemplateStatus
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
