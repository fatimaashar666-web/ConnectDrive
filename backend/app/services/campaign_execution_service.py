from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.campaign import Campaign
from app.models.campaign_run import CampaignRun
from app.services.outbox_service import enqueue_campaign_run_event
from datetime import datetime, timezone


async def create_campaign_run(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    campaign_id: UUID,
) -> CampaignRun:
    """
    Create a queued execution run for an eligible campaign.
    """

    statement = select(Campaign).where(
        Campaign.id == campaign_id,
        Campaign.organization_id == organization_id,
        Campaign.app_id == app_id,
    )

    campaign = await db.scalar(statement)

    if campaign is None:
        raise ValueError("Campaign not found.")

    if campaign.status not in {"scheduled", "running"}:
        raise ValueError(
            "Only scheduled or running campaigns can be executed."
        )
    
    if campaign.template_id is None:
        raise ValueError(
            "Campaign must have a message template."
        )

    if campaign.segment_id is None:
        raise ValueError(
            "Campaign must have a target segment."
        )

    campaign_run = CampaignRun(
        organization_id=organization_id,
        app_id=app_id,
        campaign_id=campaign_id,
        scheduled_for=campaign.scheduled_at,
        status="queued",
    )

    db.add(campaign_run)
    await db.flush()
    await enqueue_campaign_run_event(
        db,
        organization_id,
        app_id,
        campaign_run.id,
    )
    await db.commit()
    await db.refresh(campaign_run)

    return campaign_run
