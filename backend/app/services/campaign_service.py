import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.campaign import Campaign
from app.models.template import Template
from app.schemas.campaign import CampaignCreate, CampaignUpdate
from app.services.segment_service import get_segment_conditions


async def create_campaign(
    db: AsyncSession,
    organization_id: uuid.UUID,
    app_id: uuid.UUID,
    campaign_data: CampaignCreate,
) -> Campaign:
    campaign_values = campaign_data.model_dump()

    scheduled_at = campaign_values.get("scheduled_at")

    if scheduled_at is not None:
        if scheduled_at.tzinfo is None or scheduled_at.utcoffset() is None:
            raise ValueError("scheduled_at must include a timezone.")

        if scheduled_at <= datetime.now(timezone.utc):
            raise ValueError("scheduled_at must be in the future.")

    campaign = Campaign(
        organization_id=organization_id,
        app_id=app_id,
        **campaign_values,
    )

    db.add(campaign)
    await db.commit()
    await db.refresh(campaign)

    return campaign


async def get_campaigns(
    db: AsyncSession,
    organization_id: uuid.UUID,
    app_id: uuid.UUID,
) -> list[Campaign]:
    statement = (
        select(Campaign)
        .where(
            Campaign.organization_id == organization_id,
            Campaign.app_id == app_id,
        )
        .order_by(Campaign.created_at.desc())
    )

    result = await db.scalars(statement)
    return list(result.all())


async def get_campaign_by_id(
    db: AsyncSession,
    organization_id: uuid.UUID,
    app_id: uuid.UUID,
    campaign_id: uuid.UUID,
) -> Campaign | None:
    statement = select(Campaign).where(
        Campaign.organization_id == organization_id,
        Campaign.app_id == app_id,
        Campaign.id == campaign_id,
    )

    return await db.scalar(statement)


async def update_campaign(
    db: AsyncSession,
    campaign: Campaign,
    campaign_data: CampaignUpdate,
) -> Campaign:
    update_data = campaign_data.model_dump(exclude_unset=True)

    new_scheduled_at = update_data.get(
        "scheduled_at",
        campaign.scheduled_at,
    )

    new_status = update_data.get(
        "status",
        campaign.status,
    )

    if new_scheduled_at is not None:
        if (
            new_scheduled_at.tzinfo is None
            or new_scheduled_at.utcoffset() is None
        ):
            raise ValueError("scheduled_at must include a timezone.")

    if new_status == "scheduled":
        if new_scheduled_at is None:
            raise ValueError(
                "A scheduled campaign must have scheduled_at."
            )

        if new_scheduled_at <= datetime.now(timezone.utc):
            raise ValueError(
                "scheduled_at must be in the future."
            )

    if campaign.channel == "in_app" and new_status in {"scheduled", "running"}:
        template_id = update_data.get("template_id", campaign.template_id)
        segment_id = update_data.get("segment_id", campaign.segment_id)
        if template_id is None or segment_id is None:
            raise ValueError("An in-app campaign needs a template and target segment before publishing.")

        template = await db.scalar(
            select(Template).where(
                Template.id == template_id,
                Template.organization_id == campaign.organization_id,
                Template.app_id == campaign.app_id,
            )
        )
        if template is None or template.channel != "in_app":
            raise ValueError("Choose an in-app template from this app.")
        if template.status != "active":
            raise ValueError("The in-app template must be active before publishing.")

        try:
            await get_segment_conditions(
                session=db,
                organization_id=campaign.organization_id,
                app_id=campaign.app_id,
                segment_id=segment_id,
            )
        except ValueError as exc:
            raise ValueError(f"The in-app target segment is not ready: {exc}") from exc

        content = template.content
        message_type = content.get("type") if isinstance(content, dict) else None
        if not isinstance(message_type, str) or message_type not in {"banner", "modal", "carousel", "announcement", "survey"}:
            raise ValueError("In-app template type must be banner, modal, carousel, announcement, or survey.")
        if message_type in {"banner", "modal", "announcement"}:
            if any(not isinstance(content.get(field), str) or not content[field].strip() for field in ("title", "body")):
                raise ValueError("In-app banner, modal, and announcement templates need a title and body.")
        elif message_type == "carousel" and (not isinstance(content.get("slides"), list) or not content["slides"]):
            raise ValueError("In-app carousel templates need at least one slide.")
        elif message_type == "survey" and (not isinstance(content.get("questions"), list) or not content["questions"]):
            raise ValueError("In-app survey templates need at least one question.")

    for field, value in update_data.items():
        setattr(campaign, field, value)

    await db.commit()
    await db.refresh(campaign)

    return campaign


async def delete_campaign(
    db: AsyncSession,
    campaign: Campaign,
) -> None:
    await db.delete(campaign)
    await db.commit()
