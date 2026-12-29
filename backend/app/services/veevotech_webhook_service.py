import hashlib
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.campaign import Campaign
from app.models.campaign_recipient import CampaignRecipient
from app.models.campaign_run import CampaignRun
from app.models.event import Event
from app.models.webhook_event import WebhookEvent


def _first_value(payload: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if payload.get(key) is not None:
            return payload[key]
    return None


def parse_veevotech_delivery_report(payload: dict[str, Any]) -> tuple[str, str, str | None]:
    """Read the common Veevo SMS DLR shape and normalize final statuses."""
    data = payload.get("payload")
    if not isinstance(data, dict):
        data = payload.get("data")
    if not isinstance(data, dict):
        data = payload

    message_id = _first_value(
        data,
        "messageId",
        "message_id",
        "MESSAGE_ID",
        "msgid",
        "id",
    )
    status_value = _first_value(
        data,
        "status",
        "STATUS",
        "message_status",
        "delivery_status",
    )
    if not isinstance(message_id, (str, int)) or not str(message_id).strip():
        raise ValueError("Delivery report is missing its provider message ID.")
    if not isinstance(status_value, str) or not status_value.strip():
        raise ValueError("Delivery report is missing its delivery status.")

    raw_status = status_value.strip().lower().replace("-", "_").replace(" ", "_")
    delivered_statuses = {"delivered", "delivery_success", "successful_delivery"}
    failed_statuses = {"failed", "failure", "undelivered", "not_delivered", "rejected", "expired"}
    pending_statuses = {"pending", "queued", "sent", "submitted", "accepted", "processing"}
    if raw_status in delivered_statuses:
        normalized_status = "delivered"
    elif raw_status in failed_statuses:
        normalized_status = "failed"
    elif raw_status in pending_statuses:
        normalized_status = "pending"
    else:
        raise ValueError(f"Unsupported Veevo delivery status: {status_value}")

    error = _first_value(
        data,
        "ERROR_DESCRIPTION",
        "error_description",
        "ERROR_FILTER",
        "error_message",
        "statusmessage",
        "reason",
    )
    return str(message_id).strip(), normalized_status, str(error)[:1000] if error else None


async def process_veevotech_delivery_report(
    db: AsyncSession,
    payload: dict[str, Any],
) -> str:
    provider_message_id, status, error_message = parse_veevotech_delivery_report(payload)
    provider_event_id = hashlib.sha256(
        f"{provider_message_id}:{status}".encode("utf-8")
    ).hexdigest()
    now = datetime.now(timezone.utc)

    insert_event = (
        insert(WebhookEvent)
        .values(
            provider="veevotech",
            provider_event_id=provider_event_id,
            event_type="sms_delivery_report",
            payload=payload,
            processing_status="received",
        )
        .on_conflict_do_nothing(index_elements=["provider", "provider_event_id"])
        .returning(WebhookEvent.id)
    )
    inserted_id = (await db.execute(insert_event)).scalar_one_or_none()
    if inserted_id is None:
        webhook_event = await db.scalar(
            select(WebhookEvent).where(
                WebhookEvent.provider == "veevotech",
                WebhookEvent.provider_event_id == provider_event_id,
            )
        )
        if webhook_event is None:
            return "retry"
        if webhook_event.processing_status == "processed":
            return "duplicate"
    else:
        webhook_event = await db.scalar(
            select(WebhookEvent).where(WebhookEvent.id == inserted_id)
        )
    if webhook_event is None:
        return "retry"

    webhook_event.processing_status = "processing"
    webhook_event.error_message = None

    recipient = await db.scalar(
        select(CampaignRecipient)
        .join(CampaignRun, CampaignRun.id == CampaignRecipient.campaign_run_id)
        .join(Campaign, Campaign.id == CampaignRun.campaign_id)
        .where(
            CampaignRecipient.organization_id == Campaign.organization_id,
            CampaignRecipient.app_id == Campaign.app_id,
            CampaignRecipient.provider_message_id == provider_message_id,
            Campaign.channel == "sms",
        )
        .with_for_update(of=CampaignRecipient)
    )
    if recipient is None:
        webhook_event.processing_status = "failed"
        webhook_event.error_message = "No SMS campaign recipient matches this provider message ID."
        return "retry"

    webhook_event.processing_status = "processed"
    webhook_event.processed_at = now
    webhook_event.error_message = None

    if status == "pending":
        return "pending"

    if recipient.status == "delivered" or recipient.status not in {"sent", "failed"}:
        return "ignored"
    if recipient.status == status:
        return "duplicate"

    campaign_run = await db.scalar(
        select(CampaignRun)
        .where(
            CampaignRun.id == recipient.campaign_run_id,
            CampaignRun.organization_id == recipient.organization_id,
            CampaignRun.app_id == recipient.app_id,
        )
        .with_for_update()
    )
    if campaign_run is None:
        webhook_event.processing_status = "failed"
        webhook_event.error_message = "Campaign run for this SMS recipient was not found."
        return "retry"

    prior_status = recipient.status
    event_name = "sms_delivered" if status == "delivered" else "sms_delivery_failed"
    recipient.status = status
    if status == "delivered":
        recipient.delivered_at = now
        recipient.error_message = None
        campaign_run.delivered_count += 1
        if prior_status == "failed":
            campaign_run.failed_count = max(0, campaign_run.failed_count - 1)
    else:
        recipient.error_message = error_message or "Veevo reported that SMS delivery failed."
        if prior_status != "failed":
            campaign_run.failed_count += 1

    db.add(
        Event(
            organization_id=recipient.organization_id,
            app_id=recipient.app_id,
            contact_id=recipient.contact_id,
            name=event_name,
            properties={
                "campaign_id": str(campaign_run.campaign_id),
                "campaign_run_id": str(campaign_run.id),
                "campaign_recipient_id": str(recipient.id),
                "provider_message_id": provider_message_id,
                "channel": "sms",
                "provider": "VeevoSmsProvider",
                "status": status,
                **({"error_message": recipient.error_message} if status == "failed" else {}),
            },
            source="system",
            idempotency_key=f"veevotech:{provider_event_id}",
            occurred_at=now,
        )
    )
    return "processed"
