from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.api_key import ApiKey
from app.models.campaign import Campaign
from app.models.contact import Contact
from app.models.event import Event
from app.models.template import Template
from app.schemas.sdk import SDKIdentifyRequest
from app.services.segment_service import get_segment_conditions


SUPPORTED_IN_APP_TYPES = {
    "banner",
    "modal",
    "carousel",
    "announcement",
    "survey",
}


async def identify_sdk_contact(
    db: AsyncSession,
    api_key: ApiKey,
    payload: SDKIdentifyRequest,
) -> Contact:
    contact = await db.scalar(
        select(Contact).where(
            Contact.organization_id == api_key.organization_id,
            Contact.app_id == api_key.app_id,
            Contact.external_id == payload.external_id,
        )
    )
    if contact is not None and contact.status != "active":
        raise ValueError("This external ID belongs to an archived contact.")
    if contact is None:
        contact = Contact(
            organization_id=api_key.organization_id,
            app_id=api_key.app_id,
            external_id=payload.external_id,
            full_name=payload.full_name,
            custom_attributes=payload.custom_attributes,
            status="active",
        )
        db.add(contact)
    else:
        if payload.full_name is not None:
            contact.full_name = payload.full_name
        if payload.custom_attributes:
            contact.custom_attributes = {
                **(contact.custom_attributes or {}),
                **payload.custom_attributes,
            }
    await db.commit()
    await db.refresh(contact)
    return contact


async def get_eligible_in_app_messages(
    db: AsyncSession,
    api_key: ApiKey,
    external_id: str,
) -> list[dict]:
    contact = await db.scalar(
        select(Contact).where(
            Contact.organization_id == api_key.organization_id,
            Contact.app_id == api_key.app_id,
            Contact.external_id == external_id,
            Contact.status == "active",
        )
    )
    if contact is None:
        return []

    now = datetime.now(timezone.utc)
    candidates = await db.execute(
        select(Campaign, Template.content)
        .join(
            Template,
            (Template.id == Campaign.template_id)
            & (Template.organization_id == Campaign.organization_id)
            & (Template.app_id == Campaign.app_id),
        )
        .where(
            Campaign.organization_id == api_key.organization_id,
            Campaign.app_id == api_key.app_id,
            Campaign.channel == "in_app",
            Campaign.status.in_(("running", "scheduled")),
            Campaign.template_id.is_not(None),
            Campaign.segment_id.is_not(None),
            (Campaign.scheduled_at.is_(None) | (Campaign.scheduled_at <= now)),
            Template.channel == "in_app",
            Template.status == "active",
        )
        .order_by(Campaign.created_at.desc())
    )

    messages: list[dict] = []
    for campaign, content in candidates.all():
        segment_id = campaign.segment_id
        if segment_id is None:
            continue

        try:
            segment_condition = await get_segment_conditions(
                session=db,
                organization_id=api_key.organization_id,
                app_id=api_key.app_id,
                segment_id=segment_id,
            )
        except ValueError:
            continue

        is_member = await db.scalar(
            select(Contact.id).where(
                Contact.id == contact.id,
                Contact.organization_id == api_key.organization_id,
                Contact.app_id == api_key.app_id,
                segment_condition,
            )
        )
        if is_member is None or not isinstance(content, dict):
            continue

        message_type = content.get("type")
        if not isinstance(message_type, str) or message_type not in SUPPORTED_IN_APP_TYPES:
            continue

        messages.append({
            "campaign_id": campaign.id,
            "name": campaign.name,
            "content": content,
        })
    return messages


async def track_in_app_message_event(
    db: AsyncSession,
    api_key: ApiKey,
    external_id: str,
    campaign_id: UUID,
    event_type: str,
    idempotency_key: str | None,
    properties: dict,
) -> None:
    if event_type not in {"impression", "click"}:
        raise ValueError("Unsupported in-app event type.")

    contact = await db.scalar(
        select(Contact).where(
            Contact.organization_id == api_key.organization_id,
            Contact.app_id == api_key.app_id,
            Contact.external_id == external_id,
            Contact.status == "active",
        )
    )
    if contact is None:
        raise ValueError("Active contact not found for this external ID.")

    campaign = await db.scalar(
        select(Campaign).where(
            Campaign.id == campaign_id,
            Campaign.organization_id == api_key.organization_id,
            Campaign.app_id == api_key.app_id,
            Campaign.channel == "in_app",
        )
    )
    if campaign is None:
        raise ValueError("In-app campaign not found.")

    if idempotency_key:
        existing_event = await db.scalar(
            select(Event.id).where(
                Event.app_id == api_key.app_id,
                Event.idempotency_key == idempotency_key,
            )
        )
        if existing_event is not None:
            return

    db.add(Event(
        organization_id=api_key.organization_id,
        app_id=api_key.app_id,
        contact_id=contact.id,
        name=f"in_app_message_{event_type}",
        properties={**properties, "campaign_id": str(campaign_id)},
        source="sdk",
        idempotency_key=idempotency_key,
        occurred_at=datetime.now(timezone.utc),
    ))
    await db.commit()
