from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.campaign_recipient import CampaignRecipient
from app.models.campaign_run import CampaignRun
from app.models.delivery_attempt import DeliveryAttempt
from app.services.campaign_delivery_service import (
    finalize_campaign_run,
    send_campaign_recipient,
)


STALE_DELIVERY_TIMEOUT = timedelta(minutes=10)
RESEND_SAFE_RETRY_WINDOW = timedelta(hours=23)


async def recover_stuck_recipients(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    campaign_run_id: UUID,
    now: datetime | None = None,
) -> dict:
    """
    Recover recipients left in sending status after a worker crash.

    Resend emails are retried with the same idempotency key
    within the safe retry window. Other uncertain deliveries
    are marked failed to avoid accidental duplicate messages.
    """

    now = now or datetime.now(timezone.utc)
    stale_before = now - STALE_DELIVERY_TIMEOUT
    resend_safe_after = now - RESEND_SAFE_RETRY_WINDOW

    # Always lock the campaign run first.
    # This keeps the lock order consistent with delivery processing.
    campaign_run = await db.scalar(
        select(CampaignRun)
        .where(
            CampaignRun.id == campaign_run_id,
            CampaignRun.organization_id == organization_id,
            CampaignRun.app_id == app_id,
        )
        .with_for_update()
    )

    if campaign_run is None:
        raise ValueError("Campaign run not found.")

    if campaign_run.status not in ("queued", "processing"):
        await db.commit()
        return {
            "recovered_for_retry": 0,
            "marked_unknown": 0,
        }

    result = await db.execute(
        select(DeliveryAttempt)
        .join(
            CampaignRecipient,
            CampaignRecipient.id
            == DeliveryAttempt.campaign_recipient_id,
        )
        .where(
            DeliveryAttempt.organization_id == organization_id,
            DeliveryAttempt.app_id == app_id,
            CampaignRecipient.organization_id == organization_id,
            CampaignRecipient.app_id == app_id,
            CampaignRecipient.campaign_run_id == campaign_run_id,
            CampaignRecipient.status == "sending",
            DeliveryAttempt.status == "processing",
            DeliveryAttempt.attempted_at.is_not(None),
            DeliveryAttempt.attempted_at <= stale_before,
        )
        .order_by(
            DeliveryAttempt.attempted_at,
            DeliveryAttempt.id,
        )
        .with_for_update(
            skip_locked=True,
            of=DeliveryAttempt,
        )
    )

    attempts = result.scalars().all()

    recovered_for_retry = 0
    marked_unknown = 0

    for attempt in attempts:
        recipient = await db.scalar(
            select(CampaignRecipient)
            .where(
                CampaignRecipient.id
                == attempt.campaign_recipient_id,
                CampaignRecipient.organization_id
                == organization_id,
                CampaignRecipient.app_id == app_id,
                CampaignRecipient.campaign_run_id
                == campaign_run_id,
            )
            .with_for_update()
        )

        if recipient is None or recipient.status != "sending":
            continue

        attempt.status = "failed"
        attempt.finished_at = now
        attempt.error_code = "delivery_interrupted"

        if (
            attempt.provider == "ResendEmailProvider"
            and attempt.idempotency_key
            and attempt.attempted_at is not None
            and attempt.attempted_at >= resend_safe_after
        ):
            attempt.error_message = (
                "Worker interrupted during email delivery. "
                "Retrying with the same Resend idempotency key."
            )
            attempt.next_retry_at = now

            recipient.status = "pending"
            recipient.next_attempt_at = now
            recipient.error_message = (
                "Previous delivery was interrupted. "
                "A safe retry has been scheduled."
            )

            campaign_run.status = "processing"
            recovered_for_retry += 1

        else:
            attempt.error_code = "delivery_outcome_unknown"
            attempt.error_message = (
                "Worker stopped during delivery. The provider's "
                "final delivery outcome could not be confirmed. "
                "Automatic retry was avoided to prevent duplicates."
            )
            attempt.next_retry_at = None

            recipient.status = "failed"
            recipient.next_attempt_at = None
            recipient.error_message = (
                "Delivery outcome unknown. Automatic retry was "
                "avoided to prevent duplicate notifications."
            )

            campaign_run.processed_recipients += 1
            campaign_run.failed_count += 1

            finalize_campaign_run(campaign_run)
            marked_unknown += 1

    # Commit recovery changes and release the run lock.
    await db.commit()

    return {
        "recovered_for_retry": recovered_for_retry,
        "marked_unknown": marked_unknown,
    }


async def process_campaign_run(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    campaign_run_id: UUID,
    batch_size: int = 100,
) -> dict:
    if batch_size < 1 or batch_size > 500:
        raise ValueError("Batch size must be between 1 and 500.")

    campaign_run = await db.scalar(
        select(CampaignRun)
        .where(
            CampaignRun.id == campaign_run_id,
            CampaignRun.organization_id == organization_id,
            CampaignRun.app_id == app_id,
        )
    )

    if campaign_run is None:
        raise ValueError("Campaign run not found.")

    if campaign_run.status not in ("queued", "processing"):
        raise ValueError(
            "Campaign run cannot be processed in its current status."
        )

    recovery = await recover_stuck_recipients(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
        campaign_run_id=campaign_run_id,
    )

    processed_in_batch = 0

    # Important: select only ONE recipient at a time.
    # The run lock prevents another worker from selecting
    # the same recipient before it is marked as sending.
    for _ in range(batch_size):
        campaign_run = await db.scalar(
            select(CampaignRun)
            .where(
                CampaignRun.id == campaign_run_id,
                CampaignRun.organization_id == organization_id,
                CampaignRun.app_id == app_id,
            )
            .with_for_update()
        )

        if campaign_run is None:
            raise ValueError("Campaign run not found.")

        if campaign_run.status not in ("queued", "processing"):
            break

        now = datetime.now(timezone.utc)

        recipient_id = await db.scalar(
            select(CampaignRecipient.id)
            .where(
                CampaignRecipient.organization_id == organization_id,
                CampaignRecipient.app_id == app_id,
                CampaignRecipient.campaign_run_id == campaign_run_id,
                CampaignRecipient.status == "pending",
                or_(
                    CampaignRecipient.next_attempt_at.is_(None),
                    CampaignRecipient.next_attempt_at <= now,
                ),
            )
            .order_by(
                CampaignRecipient.created_at,
                CampaignRecipient.id,
            )
            .limit(1)
        )

        if recipient_id is None:
            # Release the campaign run lock.
            await db.commit()
            break

        await send_campaign_recipient(
            db=db,
            organization_id=organization_id,
            app_id=app_id,
            campaign_run_id=campaign_run_id,
            recipient_id=recipient_id,
        )

        # send_campaign_recipient commits after claiming the
        # recipient as sending. Another worker can now safely
        # claim a different pending recipient.

        processed_in_batch += 1

    status_result = await db.execute(
        select(
            CampaignRecipient.status,
            func.count(CampaignRecipient.id),
        )
        .where(
            CampaignRecipient.organization_id == organization_id,
            CampaignRecipient.app_id == app_id,
            CampaignRecipient.campaign_run_id == campaign_run_id,
        )
        .group_by(CampaignRecipient.status)
    )

    status_counts = {
        status: count
        for status, count in status_result.all()
    }

    remaining = await db.scalar(
        select(func.count(CampaignRecipient.id)).where(
            CampaignRecipient.organization_id == organization_id,
            CampaignRecipient.app_id == app_id,
            CampaignRecipient.campaign_run_id == campaign_run_id,
            CampaignRecipient.status == "pending",
        )
    )

    due_remaining = await db.scalar(
        select(func.count(CampaignRecipient.id)).where(
            CampaignRecipient.organization_id == organization_id,
            CampaignRecipient.app_id == app_id,
            CampaignRecipient.campaign_run_id == campaign_run_id,
            CampaignRecipient.status == "pending",
            or_(
                CampaignRecipient.next_attempt_at.is_(None),
                CampaignRecipient.next_attempt_at
                <= datetime.now(timezone.utc),
            ),
        )
    )

    await db.commit()

    return {
        "campaign_run_id": campaign_run_id,
        "batch_size": batch_size,
        "processed_in_batch": processed_in_batch,
        "sent": status_counts.get("sent", 0),
        "skipped": status_counts.get("skipped", 0),
        "failed": status_counts.get("failed", 0),
        "remaining_pending": remaining or 0,
        "due_pending": due_remaining or 0,
        "recovered_for_retry": recovery["recovered_for_retry"],
        "marked_unknown": recovery["marked_unknown"],
        "message": (
            "Campaign batch processed successfully."
            if processed_in_batch
            else "No due recipients found. Pending retries may be scheduled for later."
        ),
    }
