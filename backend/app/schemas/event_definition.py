from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


EventDefinitionStatus = Literal["active", "archived"]


class EventDefinitionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    properties_schema: dict = Field(default_factory=dict)


class EventDefinitionUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    properties_schema: dict | None = None

    @model_validator(mode="after")
    def validate_update_fields(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")

        if "name" in self.model_fields_set and self.name is None:
            raise ValueError("Name cannot be null.")

        if (
            "properties_schema" in self.model_fields_set
            and self.properties_schema is None
        ):
            raise ValueError("Properties schema cannot be null.")

        return self


class EventDefinitionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    app_id: UUID
    name: str
    description: str | None
    properties_schema: dict
    status: EventDefinitionStatus
    created_by_user_id: UUID | None
    created_at: datetime
    updated_at: datetime
