from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.campaign_run import CampaignRun
from app.models.outbox_event import OutboxEvent
from app.services.campaign_recipient_service import create_campaign_recipients


CAMPAIGN_RUN_CREATED = "campaign.run.created"
MAX_OUTBOX_ATTEMPTS = 8
MAX_RETRY_DELAY = timedelta(minutes=5)


async def enqueue_campaign_run_event(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    campaign_run_id: UUID,
) -> OutboxEvent:
    """Record run work in the same transaction as the run itself."""
    dedupe_key = f"campaign.run.created:{campaign_run_id}"
    event = await db.scalar(
        select(OutboxEvent).where(OutboxEvent.dedupe_key == dedupe_key)
    )
    if event is None:
        event = OutboxEvent(
            organization_id=organization_id,
            app_id=app_id,
            campaign_run_id=campaign_run_id,
            event_type=CAMPAIGN_RUN_CREATED,
            dedupe_key=dedupe_key,
            status="pending",
            attempts=0,
        )
        db.add(event)
        await db.flush()
    return event


async def publish_campaign_run_events(
    db: AsyncSession,
    limit: int = 100,
    now: datetime | None = None,
) -> dict[str, int]:
    """Prepare campaign recipients from durable, retryable outbox work."""
    if not 1 <= limit <= 500:
        raise ValueError("Outbox batch size must be between 1 and 500.")

    now = now or datetime.now(timezone.utc)
    result = await db.execute(
        select(OutboxEvent)
        .where(
            OutboxEvent.event_type == CAMPAIGN_RUN_CREATED,
            OutboxEvent.status == "pending",
            OutboxEvent.available_at <= now,
        )
        .order_by(OutboxEvent.created_at, OutboxEvent.id)
        .limit(limit)
        .with_for_update(skip_locked=True)
    )

    events = result.scalars().all()
    published = 0
    failed = 0

    for event in events:
        event.attempts += 1
        await db.flush()

        try:
            async with db.begin_nested():
                run = await db.scalar(
                    select(CampaignRun)
                    .where(
                        CampaignRun.id == event.campaign_run_id,
                        CampaignRun.organization_id == event.organization_id,
                        CampaignRun.app_id == event.app_id,
                    )
                    .with_for_update()
                )

                if run is None:
                    raise ValueError("Campaign run for outbox event is missing.")

                if run.recipients_created_at is None:
                    if run.status != "queued":
                        raise ValueError(
                            "Campaign run is not queued for recipient preparation."
                        )
                    await create_campaign_recipients(
                        db=db,
                        organization_id=event.organization_id,
                        app_id=event.app_id,
                        campaign_run_id=run.id,
                        commit=False,
                    )

            event.status = "published"
            event.published_at = now
            event.last_error = None
            published += 1
        except Exception as exc:
            event.last_error = (str(exc).strip() or type(exc).__name__)[:1000]
            if event.attempts >= MAX_OUTBOX_ATTEMPTS:
                event.status = "failed"
                failed += 1
            else:
                delay_seconds = min(2 ** event.attempts, int(MAX_RETRY_DELAY.total_seconds()))
                event.available_at = now + timedelta(seconds=delay_seconds)

    await db.commit()
    return {"published": published, "failed": failed}
