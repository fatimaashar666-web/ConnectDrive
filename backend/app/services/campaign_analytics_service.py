from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.campaign import Campaign
from app.models.campaign_run import CampaignRun
from app.models.campaign_recipient import CampaignRecipient


RECIPIENT_STATUSES = (
    "pending",
    "queued",
    "sending",
    "sent",
    "delivered",
    "failed",
    "skipped",
)


def empty_status_counts() -> dict[str, int]:
    return {status: 0 for status in RECIPIENT_STATUSES}


async def get_campaign_analytics(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    campaign_id: UUID,
) -> dict | None:

    campaign = await db.scalar(
        select(Campaign).where(
            Campaign.id == campaign_id,
            Campaign.organization_id == organization_id,
            Campaign.app_id == app_id,
        )
    )

    if campaign is None:
        return None

    runs_result = await db.scalars(
        select(CampaignRun)
        .where(
            CampaignRun.campaign_id == campaign_id,
            CampaignRun.organization_id == organization_id,
            CampaignRun.app_id == app_id,
        )
        .order_by(CampaignRun.created_at.desc())
    )

    runs = list(runs_result.all())

    run_ids = [run.id for run in runs]

    counts_by_run: dict[UUID, dict[str, int]] = {
        run_id: empty_status_counts()
        for run_id in run_ids
    }

    if run_ids:
        result = await db.execute(
            select(
                CampaignRecipient.campaign_run_id,
                CampaignRecipient.status,
                func.count(CampaignRecipient.id),
            )
            .where(
                CampaignRecipient.organization_id == organization_id,
                CampaignRecipient.app_id == app_id,
                CampaignRecipient.campaign_run_id.in_(run_ids),
            )
            .group_by(
                CampaignRecipient.campaign_run_id,
                CampaignRecipient.status,
            )
        )

        for run_id, recipient_status, count in result.all():
            if recipient_status in RECIPIENT_STATUSES:
                counts_by_run[run_id][recipient_status] = count

    total_counts = empty_status_counts()
    run_analytics = []

    for run in runs:
        counts = counts_by_run[run.id]

        for recipient_status in RECIPIENT_STATUSES:
            total_counts[recipient_status] += counts[recipient_status]

        run_total = sum(counts.values())

        run_analytics.append({
            "campaign_run_id": run.id,
            "status": run.status,
            "total_recipients": run_total,
            "pending_count": counts["pending"],
            "queued_count": counts["queued"],
            "sending_count": counts["sending"],
            "sent_count": counts["sent"],
            "delivered_count": counts["delivered"],
            "failed_count": counts["failed"],
            "skipped_count": counts["skipped"],
            "created_at": run.created_at,
        })

    total_recipients = sum(total_counts.values())

    processed_count = (
        total_counts["sent"]
        + total_counts["delivered"]
        + total_counts["failed"]
        + total_counts["skipped"]
    )

    delivery_rate = (
        total_counts["delivered"] / total_recipients * 100
        if total_recipients
        else 0.0
    )

    failure_rate = (
        total_counts["failed"] / total_recipients * 100
        if total_recipients
        else 0.0
    )

    return {
        "campaign_id": campaign.id,
        "campaign_name": campaign.name,
        "total_runs": len(runs),
        "total_recipients": total_recipients,
        "processed_count": processed_count,
        "pending_count": total_counts["pending"],
        "queued_count": total_counts["queued"],
        "sending_count": total_counts["sending"],
        "sent_count": total_counts["sent"],
        "delivered_count": total_counts["delivered"],
        "failed_count": total_counts["failed"],
        "skipped_count": total_counts["skipped"],
        "delivery_rate": round(delivery_rate, 2),
        "failure_rate": round(failure_rate, 2),
        "runs": run_analytics,
    }