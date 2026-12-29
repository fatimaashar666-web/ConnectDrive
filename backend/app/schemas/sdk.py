import json
from typing import Literal

from urllib.parse import urlsplit
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator


class WebPushKeys(BaseModel):
    p256dh: str = Field(min_length=1, max_length=256)
    auth: str = Field(min_length=1, max_length=256)


class WebPushSubscription(BaseModel):
    endpoint: str = Field(min_length=16, max_length=1024)
    keys: WebPushKeys

    @field_validator("endpoint")
    @classmethod
    def require_https(cls, value: str) -> str:
        parsed = urlsplit(value)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.fragment
            or parsed.port not in (None, 443)
        ):
            raise ValueError(
                "Web Push subscription endpoint must be a valid HTTPS URL on port 443."
            )
        return value


class WebPushRegistrationRequest(BaseModel):
    external_id: str = Field(min_length=8, max_length=255)
    subscription: WebPushSubscription
    consent_granted: Literal[True]


class WebPushRegistrationResponse(BaseModel):
    contact_id: UUID
    identity_id: UUID
    subscription_id: UUID
    status: Literal["subscribed"]


class SDKIdentifyRequest(BaseModel):
    external_id: str = Field(min_length=8, max_length=255)
    full_name: str | None = Field(default=None, max_length=200)
    custom_attributes: dict = Field(default_factory=dict)


class SDKIdentifyResponse(BaseModel):
    contact_id: UUID
    external_id: str


class InAppMessageResponse(BaseModel):
    campaign_id: UUID
    name: str
    content: dict


class InAppMessageTrackRequest(BaseModel):
    external_id: str = Field(min_length=8, max_length=255)
    campaign_id: UUID
    idempotency_key: str | None = Field(default=None, max_length=255)
    properties: dict = Field(default_factory=dict, max_length=50)

    @model_validator(mode="after")
    def validate_properties_size(self):
        if len(json.dumps(self.properties, ensure_ascii=False)) > 8192:
            raise ValueError("In-app event properties cannot exceed 8 KB.")
        return self


class InAppMessageTrackResponse(BaseModel):
    message: str
