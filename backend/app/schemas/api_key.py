from datetime import datetime, timezone
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ApiKeyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    key_type: Literal["public", "secret"]
    expires_at: datetime | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("API key name cannot be empty.")
        return value

    @field_validator("expires_at")
    @classmethod
    def validate_expiration(
        cls,
        value: datetime | None,
    ) -> datetime | None:
        if value is None:
            return None

        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Expiration must include a timezone.")

        if value <= datetime.now(timezone.utc):
            raise ValueError("Expiration must be in the future.")

        return value


class ApiKeyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    app_id: UUID
    name: str
    key_prefix: str
    key_type: Literal["public", "secret"]
    status: Literal["active", "revoked"]
    last_used_at: datetime | None
    expires_at: datetime | None
    revoked_at: datetime | None
    created_at: datetime


class ApiKeyCreatedResponse(ApiKeyResponse):
    api_key: str