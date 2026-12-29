from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.services.segment_validator import validate_segment_rule


class SegmentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    segment_type: str = "dynamic"
    
    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Segment name cannot be empty.")
        return value

    @field_validator("segment_type")
    @classmethod
    def validate_segment_type(cls, value: str) -> str:
        if value != "dynamic":
            raise ValueError("Only dynamic segments are currently supported.")
        return value


class SegmentResponse(BaseModel):
    id: UUID
    organization_id: UUID
    app_id: UUID
    name: str
    description: str | None
    segment_type: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SegmentRuleCreate(BaseModel):
    field: str = Field(min_length=1, max_length=100)
    operator: str = Field(min_length=1, max_length=30)
    value: dict[str, Any]
    logical_group: int = Field(default=0, ge=0)
    position: int = Field(default=0, ge=0)

    @field_validator("field", "operator")
    @classmethod
    def validate_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Field and operator cannot be empty.")
        return value

    @field_validator("value")
    @classmethod
    def validate_rule_value(cls, value: dict[str, Any]) -> dict[str, Any]:
        if "value" not in value:
            raise ValueError("Rule value must contain a 'value' key.")
        return value

    @field_validator("value")
    @classmethod
    def validate_rule(cls, value: dict[str, Any], info):
        field = info.data.get("field")
        operator = info.data.get("operator")

        if field and operator:
            validate_segment_rule(
                field=field,
                operator=operator,
                value=value["value"],
            )

        return value


class SegmentRuleResponse(BaseModel):
    id: UUID
    organization_id: UUID
    app_id: UUID
    segment_id: UUID
    field: str
    operator: str
    value: dict[str, Any]
    logical_group: int
    position: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SegmentContactResponse(BaseModel):
    id: UUID
    external_id: str | None
    first_name: str | None
    last_name: str | None
    full_name: str | None
    custom_attributes: dict[str, Any]
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
