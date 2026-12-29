
from typing import Any, Literal
from uuid import UUID
from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)
from urllib.parse import urlsplit


IdentityChannel = Literal[
    "email",
    "phone",
    "web_push",
    "external",
]


class ContactIdentityCreate(BaseModel):
    channel: IdentityChannel
    identifier: str = Field(min_length=1, max_length=1024)
    is_primary: bool = False
    identity_metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("identifier")
    @classmethod
    def clean_identifier(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Identifier cannot be blank.")

        return value

    @model_validator(mode="after")
    def validate_web_push_subscription(self):
        if self.channel != "web_push":
            return self

        endpoint = urlsplit(self.identifier)
        if (
            endpoint.scheme != "https"
            or not endpoint.hostname
            or endpoint.username is not None
            or endpoint.password is not None
            or endpoint.fragment
            or endpoint.port not in (None, 443)
        ):
            raise ValueError(
                "Web Push identifier must be a valid HTTPS subscription endpoint."
            )

        keys = self.identity_metadata.get("keys")
        if not isinstance(keys, dict) or not all(
            isinstance(keys.get(name), str) and keys[name].strip()
            for name in ("p256dh", "auth")
        ):
            raise ValueError(
                "Web Push identity_metadata must include keys.p256dh and keys.auth."
            )

        return self


class ContactIdentityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    app_id: UUID
    contact_id: UUID
    channel: IdentityChannel
    identifier: str
    normalized_identifier: str
    is_primary: bool
    is_verified: bool
    identity_metadata: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class ContactIdentityVerificationRequest(BaseModel):
    token: str = Field(min_length=1, max_length=512)
