from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class CampaignRunAnalytics(BaseModel):
    campaign_run_id: UUID
    status: str
    total_recipients: int
    pending_count: int
    queued_count: int
    sending_count: int
    sent_count: int
    delivered_count: int
    failed_count: int
    skipped_count: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CampaignAnalyticsResponse(BaseModel):
    campaign_id: UUID
    campaign_name: str
    total_runs: int
    total_recipients: int
    processed_count: int
    pending_count: int
    queued_count: int
    sending_count: int
    sent_count: int
    delivered_count: int
    failed_count: int
    skipped_count: int
    delivery_rate: float
    failure_rate: float
    runs: list[CampaignRunAnalytics]