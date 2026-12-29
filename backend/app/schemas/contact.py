from typing import Any, Literal
from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ContactCreate(BaseModel):
    external_id: str | None = Field(default=None, max_length=255)
    first_name: str | None = Field(default=None, max_length=100)
    last_name: str | None = Field(default=None, max_length=100)
    full_name: str | None = Field(default=None, max_length=200)
    custom_attributes: dict[str, Any] = Field(default_factory=dict)

    @field_validator(
        "external_id",
        "first_name",
        "last_name",
        "full_name",
        mode="before",
    )
    @classmethod
    def clean_optional_strings(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value


class ContactUpdate(BaseModel):
    first_name: str | None = Field(default=None, max_length=100)
    last_name: str | None = Field(default=None, max_length=100)
    full_name: str | None = Field(default=None, max_length=200)
    custom_attributes: dict[str, Any] = Field(default_factory=dict)

    @field_validator(
        "first_name",
        "last_name",
        "full_name",
        mode="before",
    )
    @classmethod
    def clean_optional_strings(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value


class ContactResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    app_id: UUID
    external_id: str | None
    first_name: str | None
    last_name: str | None
    full_name: str | None
    custom_attributes: dict[str, Any]
    status: Literal["active", "archived"]
    created_at: datetime
    updated_at: datetime