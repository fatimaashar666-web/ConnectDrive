import asyncio
import logging
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import AsyncSessionLocal
from app.models.campaign import Campaign
from app.models.campaign_run import CampaignRun
from app.services.campaign_batch_service import process_campaign_run
from app.services.outbox_service import (
    enqueue_campaign_run_event,
    publish_campaign_run_events,
)


logger = logging.getLogger(__name__)

WORKER_POLL_INTERVAL = 5
WORKER_BATCH_SIZE = 100


async def enqueue_due_campaigns(
    db: AsyncSession,
    now: datetime | None = None,
) -> int:
    now = now or datetime.now(timezone.utc)

    result = await db.execute(
        select(Campaign)
        .where(
            Campaign.status == "scheduled",
            Campaign.scheduled_at.is_not(None),
            Campaign.scheduled_at <= now,
        )
        .order_by(Campaign.scheduled_at, Campaign.id)
        .with_for_update(skip_locked=True)
        .limit(100)
    )

    campaigns = result.scalars().all()
    enqueued = 0

    for campaign in campaigns:
        scheduled_for = campaign.scheduled_at

        run = await db.scalar(
            select(CampaignRun).where(
                CampaignRun.campaign_id == campaign.id,
                CampaignRun.scheduled_for == scheduled_for,
            )
        )

        if run is None:
            run = CampaignRun(
                id=uuid4(),
                organization_id=campaign.organization_id,
                app_id=campaign.app_id,
                campaign_id=campaign.id,
                scheduled_for=scheduled_for,
                status="queued",
            )
            db.add(run)
            await db.flush()
            enqueued += 1

        campaign.status = "running"

        if run.status == "queued" and run.recipients_created_at is None:
            await enqueue_campaign_run_event(
                db,
                organization_id=campaign.organization_id,
                app_id=campaign.app_id,
                campaign_run_id=run.id,
            )

    await db.commit()
    return enqueued


async def run_worker_cycle(
    db: AsyncSession,
    batch_size: int = WORKER_BATCH_SIZE,
) -> dict:
    if not 1 <= batch_size <= 500:
        raise ValueError("Batch size must be between 1 and 500.")

    enqueued = await enqueue_due_campaigns(db)
    outbox_result = await publish_campaign_run_events(db)

    now = datetime.now(timezone.utc)

    result = await db.execute(
        select(CampaignRun)
        .where(
            CampaignRun.status.in_(("queued", "processing")),
            CampaignRun.recipients_created_at.is_not(None),
            or_(
                CampaignRun.scheduled_for.is_(None),
                CampaignRun.scheduled_for <= now,
            ),
        )
        .order_by(CampaignRun.created_at, CampaignRun.id)
        .limit(100)
        .with_for_update(skip_locked=True)
    )

    runs = result.scalars().all()
    processed = 0

    for run in runs:
        if run.total_recipients == 0:
            run.status = "completed"
            run.started_at = run.started_at or now
            run.completed_at = now

            campaign = await db.get(Campaign, run.campaign_id)

            if campaign is not None:
                campaign.status = "completed"

            await db.commit()
            processed += 1
            continue

        await process_campaign_run(
            db=db,
            organization_id=run.organization_id,
            app_id=run.app_id,
            campaign_run_id=run.id,
            batch_size=batch_size,
        )

        await db.refresh(run)

        campaign = await db.get(Campaign, run.campaign_id)

        if campaign is not None:
            if run.status == "completed":
                campaign.status = "completed"
            elif run.status == "failed":
                campaign.status = "failed"
            elif run.status == "processing":
                campaign.status = "running"

            await db.commit()

        processed += 1

    return {
        "scheduled_campaigns": enqueued,
        "published_outbox_events": outbox_result["published"],
        "failed_outbox_events": outbox_result["failed"],
        "processed_runs": processed,
    }


async def campaign_worker_loop() -> None:
    logger.info("ConnectDrive campaign worker started.")

    while True:
        try:
            async with AsyncSessionLocal() as db:
                result = await run_worker_cycle(db)

                if (
                    result["scheduled_campaigns"]
                    or result["published_outbox_events"]
                    or result["failed_outbox_events"]
                    or result["processed_runs"]
                ):
                    logger.info("Campaign worker cycle: %s", result)

        except asyncio.CancelledError:
            logger.info("ConnectDrive campaign worker stopped.")
            raise

        except Exception:
            logger.exception("Campaign worker cycle failed.")

        await asyncio.sleep(WORKER_POLL_INTERVAL)
