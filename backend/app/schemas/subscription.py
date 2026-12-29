
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


SubscriptionChannel = Literal[
    "email",
    "push",
    "sms",
    "in_app",
]

SubscriptionStatus = Literal[
    "subscribed",
    "unsubscribed",
]


class SubscriptionCreate(BaseModel):
    channel: SubscriptionChannel
    status: SubscriptionStatus
    consent_source: str | None = Field(default=None, max_length=100)
    subscription_metadata: dict = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_consent(self):
        if self.status == "subscribed":
            if not self.consent_source or not self.consent_source.strip():
                raise ValueError(
                    "A consent source is required when subscribing."
                )

        return self




class SubscriptionUpdate(BaseModel):
    status: SubscriptionStatus | None = None
    consent_source: str | None = Field(default=None, max_length=100)
    subscription_metadata: dict | None = None

    @model_validator(mode="after")
    def validate_update(self):
        if not self.model_fields_set:
            raise ValueError("At least one field must be provided.")

        if "status" in self.model_fields_set and self.status is None:
            raise ValueError("Status cannot be null.")

        if (
            "subscription_metadata" in self.model_fields_set
            and self.subscription_metadata is None
        ):
            raise ValueError("Subscription metadata cannot be null.")

        if (
            "consent_source" in self.model_fields_set
            and self.consent_source is not None
            and not self.consent_source.strip()
        ):
            raise ValueError("Consent source cannot be empty.")

        if (
            self.status is not None
            and (
                not self.consent_source
                or not self.consent_source.strip()
            )
        ):
            raise ValueError(
                "A consent source is required when changing subscription status."
            )

        return self


class SubscriptionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    app_id: UUID
    contact_id: UUID
    channel: str
    status: str
    consent_source: str | None
    consent_at: datetime | None
    unsubscribed_at: datetime | None
    subscription_metadata: dict
    created_at: datetime
    updated_at: datetime


class ConsentHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    app_id: UUID
    contact_id: UUID
    channel: str
    action: str
    consent_source: str
    metadata_json: dict = Field(
        validation_alias="metadata_json",
    )
    created_at: datetime

    
