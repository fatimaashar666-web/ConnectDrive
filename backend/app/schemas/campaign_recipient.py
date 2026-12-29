from datetime import datetime
from uuid import UUID
from typing import Literal

from pydantic import BaseModel, ConfigDict


CampaignRecipientStatus = Literal[
    "pending",
    "queued",
    "sending",
    "sent",
    "delivered",
    "failed",
    "skipped",
]


class CampaignRecipientResponse(BaseModel):
    id: UUID
    organization_id: UUID
    app_id: UUID
    campaign_run_id: UUID
    contact_id: UUID

    status: CampaignRecipientStatus

    recipient_address: str
    provider_message_id: str | None
    error_message: str | None

    queued_at: datetime | None
    sent_at: datetime | None
    delivered_at: datetime | None

    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)