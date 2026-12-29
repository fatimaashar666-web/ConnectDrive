from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


CampaignRunStatus = Literal[
    "queued",
    "processing",
    "completed",
    "failed",
    "cancelled",
]


class CampaignRunResponse(BaseModel):
    id: UUID
    organization_id: UUID
    app_id: UUID
    campaign_id: UUID

    status: CampaignRunStatus

    total_recipients: int
    processed_recipients: int
    sent_count: int
    delivered_count: int
    failed_count: int
    skipped_count: int
    started_at: datetime | None
    completed_at: datetime | None

    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)