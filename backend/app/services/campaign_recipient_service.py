from uuid import UUID
from datetime import datetime,timezone
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.campaign import Campaign
from app.models.campaign_recipient import CampaignRecipient
from app.models.campaign_run import CampaignRun
from app.models.contact import Contact
from app.models.contact_identity import ContactIdentity
from app.models.subscription import Subscription
from app.services.segment_service import get_segment_conditions



async def create_campaign_recipients(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    campaign_run_id: UUID,
    batch_size: int = 500,
    commit: bool = True,
) -> int:
    """Create an eligible recipient snapshot for a queued campaign run."""

    if not 1 <= batch_size <= 5000:
        raise ValueError("Batch size must be between 1 and 5000.")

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

    if campaign_run.recipients_created_at is not None:
        raise ValueError(
            "Recipients have already been created for this run."
        )

    if campaign_run.status != "queued":
        raise ValueError("Only queued campaign runs can create recipients.")

    campaign = await db.scalar(
        select(Campaign).where(
            Campaign.id == campaign_run.campaign_id,
            Campaign.organization_id == organization_id,
            Campaign.app_id == app_id,
        )
    )

    if campaign is None:
        raise ValueError("Campaign not found.")

    identity_channel_by_campaign = {
        "email": "email",
        "sms": "phone",
        "push": "web_push",
    }

    identity_channel = identity_channel_by_campaign.get(
        campaign.channel
    )

    if identity_channel is None:
        raise ValueError(
            "Recipient creation currently supports email, SMS, and push campaigns."
        )

    if campaign.segment_id is None:
        raise ValueError("Campaign must have a target segment.")

    existing_count = await db.scalar(
        select(func.count(CampaignRecipient.id)).where(
            CampaignRecipient.organization_id == organization_id,
            CampaignRecipient.app_id == app_id,
            CampaignRecipient.campaign_run_id == campaign_run_id,
        )
    )

    if existing_count:
        raise ValueError("Recipients have already been created for this run.")

    segment_conditions = await get_segment_conditions(
        session=db,
        organization_id=organization_id,
        app_id=app_id,
        segment_id=campaign.segment_id,
    )

    subscription_exists = (
        select(Subscription.id)
        .where(
            Subscription.organization_id == Contact.organization_id,
            Subscription.app_id == Contact.app_id,
            Subscription.contact_id == Contact.id,
            Subscription.channel == campaign.channel,
            Subscription.status == "subscribed",
        )
        .exists()
    )

    created_count = 0
    offset = 0

    while True:
        recipient_query = (
            select(
                Contact.id,
                ContactIdentity.identifier,
            )
            .join(
                ContactIdentity,
                ContactIdentity.organization_id == Contact.organization_id,
            )
            .where(
                Contact.organization_id == organization_id,
                Contact.app_id == app_id,
                Contact.status == "active",
                ContactIdentity.organization_id == organization_id,
                ContactIdentity.app_id == app_id,
                ContactIdentity.contact_id == Contact.id,
                ContactIdentity.channel == identity_channel,
                ContactIdentity.is_primary.is_(True),
                segment_conditions,
                subscription_exists,
            )
            .order_by(Contact.created_at.desc(), Contact.id)
            .limit(batch_size)
            .offset(offset)
        )
        if campaign.channel != "sms":
            recipient_query = recipient_query.where(
                ContactIdentity.is_verified.is_(True)
            )

        result = await db.execute(recipient_query)
        rows = result.all()

        if not rows:
            break

        for contact_id, identifier in rows:
            db.add(
                CampaignRecipient(
                    organization_id=organization_id,
                    app_id=app_id,
                    campaign_run_id=campaign_run_id,
                    contact_id=contact_id,
                    recipient_address=identifier,
                    status="pending",
                )
            )

        await db.flush()

        created_count += len(rows)
        offset += len(rows)

    campaign_run.total_recipients = created_count
    campaign_run.recipients_created_at = datetime.now(timezone.utc)

    if commit:
        await db.commit()
        await db.refresh(campaign_run)
    else:
        await db.flush()

    return created_count

async def get_campaign_run_recipients(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    campaign_run_id: UUID,
    limit: int = 100,
    offset: int = 0,
):
    """Retrieve recipients belonging to a specific campaign run."""

    if not 1 <= limit <= 500:
        raise ValueError("Limit must be between 1 and 500.")

    if offset < 0:
        raise ValueError("Offset cannot be negative.")

    recipient_query = (
        select(CampaignRecipient)
        .where(
            CampaignRecipient.organization_id == organization_id,
            CampaignRecipient.app_id == app_id,
            CampaignRecipient.campaign_run_id == campaign_run_id,
        )
        .order_by(
            CampaignRecipient.created_at,
            CampaignRecipient.id,
        )
        .limit(limit)
        .offset(offset)
    )

    result = await db.execute(recipient_query)

    return result.scalars().all()
