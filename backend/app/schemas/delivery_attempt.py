from datetime import datetime
from uuid import UUID
from typing import Literal

from pydantic import BaseModel, ConfigDict


DeliveryAttemptStatus = Literal[
    "pending",
    "processing",
    "succeeded",
    "failed",
]


class DeliveryAttemptResponse(BaseModel):
    id: UUID
    organization_id: UUID
    app_id: UUID
    campaign_recipient_id: UUID

    attempt_number: int
    status: DeliveryAttemptStatus

    provider: str | None
    provider_message_id: str | None
    error_code: str | None
    error_message: str | None

    attempted_at: datetime | None
    finished_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)