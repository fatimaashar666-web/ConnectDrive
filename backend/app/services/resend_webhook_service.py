
import base64
import hashlib
import hmac
import time
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.campaign_recipient import CampaignRecipient
from app.models.campaign_run import CampaignRun
from app.models.subscription import Subscription
from app.models.webhook_event import WebhookEvent


class WebhookSignatureError(Exception):
    """Raised when a Resend webhook signature is invalid."""


def verify_resend_signature(
    payload: bytes,
    webhook_id: str | None,
    timestamp: str | None,
    signature: str | None,
    secret: str | None,
    tolerance_seconds: int = 300,
) -> None:
    if not webhook_id or not timestamp or not signature or not secret:
        raise WebhookSignatureError(
            "Missing webhook signature headers or secret."
        )

    try:
        timestamp_int = int(timestamp)
    except ValueError as exc:
        raise WebhookSignatureError("Invalid webhook timestamp.") from exc

    if abs(time.time() - timestamp_int) > tolerance_seconds:
        raise WebhookSignatureError(
            "Webhook timestamp is outside the allowed window."
        )

    try:
        secret_value = secret.removeprefix("whsec_")
        secret_bytes = base64.b64decode(secret_value, validate=True)
    except Exception as exc:
        raise WebhookSignatureError(
            "Invalid webhook signing secret."
        ) from exc

    signed_content = (
        webhook_id.encode("utf-8")
        + b"."
        + timestamp.encode("utf-8")
        + b"."
        + payload
    )

    expected_signature = base64.b64encode(
        hmac.new(
            secret_bytes,
            signed_content,
            hashlib.sha256,
        ).digest()
    ).decode("utf-8")

    valid = any(
        item.startswith("v1,")
        and hmac.compare_digest(item[3:], expected_signature)
        for item in signature.split()
    )

    if not valid:
        raise WebhookSignatureError(
            "Webhook signature verification failed."
        )


async def process_resend_event(
    db: AsyncSession,
    webhook_id: str,
    payload: dict[str, Any],
) -> str:
    statement = (
        insert(WebhookEvent)
        .values(
            provider="resend",
            provider_event_id=webhook_id,
            event_type=payload.get("type", "unknown"),
            payload=payload,
            processing_status="received",
        )
        .on_conflict_do_nothing(
            index_elements=["provider", "provider_event_id"]
        )
        .returning(WebhookEvent.id)
    )

    result = await db.execute(statement)
    event_id = result.scalar_one_or_none()

    if event_id is None:
        event = await db.scalar(
            select(WebhookEvent)
            .where(
                WebhookEvent.provider == "resend",
                WebhookEvent.provider_event_id == webhook_id,
            )
            .with_for_update()
        )

        if event is None:
            return "retry"

        if event.processing_status == "processed":
            return "duplicate"

        # Reuse the originally stored payload for safe replay.
        payload = event.payload
    else:
        event = await db.scalar(
            select(WebhookEvent)
            .where(WebhookEvent.id == event_id)
            .with_for_update()
        )

    if event is None:
        return "retry"

    event.processing_status = "processing"
    event.error_message = None

    event_type = payload.get("type", "unknown")
    data = payload.get("data") or {}
    provider_message_id = data.get("email_id")
    now = datetime.now(timezone.utc)

    def mark_processed() -> None:
        event.processing_status = "processed"
        event.processed_at = now
        event.error_message = None

    if event_type not in {
        "email.delivered",
        "email.bounced",
        "email.complained",
    }:
        mark_processed()
        return "ignored"

    if not provider_message_id:
        mark_processed()
        event.error_message = "Webhook has no email_id."
        return "no_matching_message_id"

    recipient = await db.scalar(
        select(CampaignRecipient)
        .where(
            CampaignRecipient.provider_message_id == provider_message_id
        )
        .with_for_update()
    )

    if recipient is None:
        event.processing_status = "failed"
        event.error_message = (
            "Campaign recipient not found. Webhook delivery should be retried."
        )
        return "retry"

    if event_type == "email.delivered":
        if recipient.status == "sent":
            recipient.status = "delivered"
            recipient.delivered_at = now
            recipient.error_message = None

            campaign_run = await db.scalar(
                select(CampaignRun)
                .where(CampaignRun.id == recipient.campaign_run_id)
                .with_for_update()
            )

            if campaign_run:
                campaign_run.delivered_count += 1

    elif event_type == "email.bounced":
        if recipient.status == "sent":
            recipient.status = "failed"

            bounce = data.get("bounce") or {}
            reason = (
                bounce.get("message")
                or bounce.get("type")
                or "Email bounced."
            )
            recipient.error_message = str(reason)[:1000]

            campaign_run = await db.scalar(
                select(CampaignRun)
                .where(CampaignRun.id == recipient.campaign_run_id)
                .with_for_update()
            )

            if campaign_run:
                campaign_run.failed_count += 1

    elif event_type == "email.complained":
        subscription_statement = (
            insert(Subscription)
            .values(
                organization_id=recipient.organization_id,
                app_id=recipient.app_id,
                contact_id=recipient.contact_id,
                channel="email",
                status="unsubscribed",
                consent_source="resend_complaint",
                unsubscribed_at=now,
                subscription_metadata={
                    "reason": "email_complaint",
                    "provider": "resend",
                },
            )
            .on_conflict_do_update(
                index_elements=[
                    "organization_id",
                    "app_id",
                    "contact_id",
                    "channel",
                ],
                set_={
                    "status": "unsubscribed",
                    "consent_source": "resend_complaint",
                    "unsubscribed_at": now,
                    "updated_at": now,
                },
            )
        )
        await db.execute(subscription_statement)

    mark_processed()
    return "processed"
