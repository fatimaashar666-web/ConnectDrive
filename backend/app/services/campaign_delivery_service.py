import re
from datetime import datetime, timedelta, timezone
from typing import cast
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.campaign import Campaign
from app.models.campaign_recipient import CampaignRecipient
from app.models.campaign_run import CampaignRun
from app.models.contact import Contact
from app.models.contact_identity import ContactIdentity
from app.models.delivery_attempt import DeliveryAttempt
from app.models.event import Event
from app.models.subscription import Subscription
from app.models.template import Template
from app.services.email_provider import (
    DevelopmentEmailProvider,
    EmailDeliveryError,
    EmailProvider,
    ResendEmailProvider,
)
from app.services.push_provider import PushDeliveryError, PushProvider
from app.services.web_push_provider import WebPushProvider
from app.services.web_push_crypto import decrypt_web_push_subscription
from app.services.sms_provider import (
    DevelopmentSmsProvider,
    SmsDeliveryError,
    SmsProvider,
    VeevoSmsProvider,
)


MAX_DELIVERY_ATTEMPTS = 3

RETRY_DELAYS = {
    1: timedelta(seconds=60),
    2: timedelta(minutes=5),
}


def personalize_content(
    content: str | None,
    contact: Contact,
) -> str:
    if content is None:
        raise ValueError("Personalized content cannot be None.")

    first_name = contact.first_name or ""
    last_name = contact.last_name or ""

    full_name = (
        contact.full_name
        or " ".join(
            part for part in (first_name, last_name) if part
        )
    )

    values = {
        "first_name": first_name,
        "last_name": last_name,
        "full_name": full_name,
    }

    pattern = re.compile(
        r"{{\s*(first_name|last_name|full_name)\s*}}"
    )

    return pattern.sub(
        lambda match: values[match.group(1)],
        content,
    )


def finalize_campaign_run(campaign_run: CampaignRun) -> None:
    if (
        campaign_run.processed_recipients
        >= campaign_run.total_recipients
    ):
        if (
            campaign_run.total_recipients > 0
            and campaign_run.failed_count
            == campaign_run.total_recipients
        ):
            campaign_run.status = "failed"
        else:
            campaign_run.status = "completed"

        campaign_run.completed_at = datetime.now(timezone.utc)


async def send_campaign_recipient(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    campaign_run_id: UUID,
    recipient_id: UUID,
    provider: EmailProvider | PushProvider | SmsProvider | None = None,
) -> dict:
    now = datetime.now(timezone.utc)

    # 1. Lock campaign run.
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
        raise ValueError(
            "Campaign run cannot process recipients in its current status."
        )

    # 2. Retrieve campaign.
    campaign = await db.scalar(
        select(Campaign).where(
            Campaign.id == campaign_run.campaign_id,
            Campaign.organization_id == organization_id,
            Campaign.app_id == app_id,
        )
    )

    if campaign is None:
        raise ValueError("Campaign not found.")

    # 3. Select provider and identity channel.
    if campaign.channel == "email":
        if provider is None:
            if settings.EMAIL_PROVIDER == "resend":
                provider = ResendEmailProvider(
                    api_key=settings.RESEND_API_KEY,
                    from_email=settings.EMAIL_FROM,
                )
            elif settings.EMAIL_PROVIDER == "development":
                provider = DevelopmentEmailProvider()
            else:
                raise ValueError(
                    f"Unsupported email provider: {settings.EMAIL_PROVIDER}"
                )

        identity_channel = "email"

    elif campaign.channel == "push":
        if provider is None:
            if settings.PUSH_PROVIDER != "webpush":
                raise ValueError(
                    f"Unsupported push provider: {settings.PUSH_PROVIDER}"
                )
            provider = WebPushProvider(
                vapid_private_key=settings.WEB_PUSH_VAPID_PRIVATE_KEY or "",
                vapid_subject=settings.WEB_PUSH_VAPID_SUBJECT or "",
            )

        identity_channel = "web_push"

    elif campaign.channel == "sms":
        if provider is None:
            if settings.SMS_PROVIDER == "development":
                provider = DevelopmentSmsProvider()
            elif settings.SMS_PROVIDER == "veevotech":
                provider = VeevoSmsProvider(
                    base_url=settings.VEEVO_SMS_BASE_URL or "",
                    api_key=settings.VEEVO_SMS_API_KEY or "",
                    sender=settings.VEEVO_SMS_SENDER,
                )
            else:
                raise ValueError(
                    f"Unsupported SMS provider: {settings.SMS_PROVIDER}"
                )
        identity_channel = "phone"
        

    else:
        raise ValueError(
            "Only email, SMS, and push campaigns are supported."
        )

    # 4. Validate campaign template.
    if campaign.template_id is None:
        raise ValueError("Campaign does not have an assigned template.")

    template = await db.scalar(
        select(Template).where(
            Template.id == campaign.template_id,
            Template.organization_id == organization_id,
            Template.app_id == app_id,
        )
    )

    if template is None:
        raise ValueError("Campaign template not found.")

    if template.channel != campaign.channel:
        raise ValueError(
            "Campaign template channel must match campaign channel."
        )

    if template.status != "active":
        raise ValueError("Campaign template is not active.")

    if not isinstance(template.content, dict):
        raise ValueError("Template content must be a JSON object.")

    # 5. Validate channel-specific template content.
    subject: str | None = None
    push_title: str | None = None
    body: str | None = None
    push_data: dict[str, str] = {}

    if campaign.channel == "email":
        if (
            not isinstance(template.subject, str)
            or not template.subject.strip()
        ):
            raise ValueError("Template email subject cannot be empty.")

        subject = template.subject

        raw_body = template.content.get("body")

        if not isinstance(raw_body, str) or not raw_body.strip():
            raise ValueError("Template email body cannot be empty.")

        body = raw_body

    elif campaign.channel == "sms":
        raw_body = template.content.get("body")
        if not isinstance(raw_body, str) or not raw_body.strip():
            raise ValueError("SMS template body cannot be empty.")
        if len(raw_body) > 1600:
            raise ValueError("SMS template body cannot exceed 1600 characters.")
        body = raw_body

    else:
        raw_title = template.content.get("title")
        raw_body = template.content.get("body")
        raw_data = template.content.get("data", {})

        if not isinstance(raw_title, str) or not raw_title.strip():
            raise ValueError("Push template title cannot be empty.")

        if not isinstance(raw_body, str) or not raw_body.strip():
            raise ValueError("Push template body cannot be empty.")

        if not isinstance(raw_data, dict):
            raise ValueError("Push template data must be a JSON object.")

        if any(
            not isinstance(key, str) or not isinstance(value, str)
            for key, value in raw_data.items()
        ):
            raise ValueError(
                "Push template data keys and values must be strings."
            )

        push_title = raw_title
        body = raw_body
        push_data = {
            key: value
            for key, value in raw_data.items()
        }

    # 6. Lock recipient.
    recipient = await db.scalar(
        select(CampaignRecipient)
        .where(
            CampaignRecipient.id == recipient_id,
            CampaignRecipient.organization_id == organization_id,
            CampaignRecipient.app_id == app_id,
            CampaignRecipient.campaign_run_id == campaign_run_id,
        )
        .with_for_update()
    )

    if recipient is None:
        raise ValueError("Campaign recipient not found.")

    if recipient.status != "pending":
        raise ValueError("Only pending recipients can be processed.")

    if (
        recipient.next_attempt_at is not None
        and recipient.next_attempt_at > now
    ):
        raise ValueError("Recipient is not due for retry yet.")

    # 7. Lock contact.
    contact = await db.scalar(
        select(Contact)
        .where(
            Contact.id == recipient.contact_id,
            Contact.organization_id == organization_id,
            Contact.app_id == app_id,
        )
        .with_for_update()
    )

    if contact is None:
        raise ValueError("Recipient contact not found.")

    # 8. Recheck channel consent.
    subscription = await db.scalar(
        select(Subscription)
        .where(
            Subscription.organization_id == organization_id,
            Subscription.app_id == app_id,
            Subscription.contact_id == contact.id,
            Subscription.channel == campaign.channel,
            Subscription.status == "subscribed",
        )
        .with_for_update()
    )

    # 9. Recheck verified primary identity.
    identity_query = select(ContactIdentity).where(
            ContactIdentity.organization_id == organization_id,
            ContactIdentity.app_id == app_id,
            ContactIdentity.contact_id == contact.id,
            ContactIdentity.channel == identity_channel,
            ContactIdentity.is_primary.is_(True),
            ContactIdentity.identifier == recipient.recipient_address,
        )
    if campaign.channel != "sms":
        identity_query = identity_query.where(
            ContactIdentity.is_verified.is_(True)
        )
    identity = await db.scalar(
        identity_query
        .with_for_update()
    )

    # 10. Skip if eligibility has changed.
    if (
        contact.status != "active"
        or subscription is None
        or identity is None
    ):
        recipient.status = "skipped"
        recipient.next_attempt_at = None

        if campaign.channel == "email":
            recipient.error_message = (
                "Recipient is no longer eligible: active contact, "
                "verified primary email identity, and email consent "
                "are required."
            )
        elif campaign.channel == "sms":
            recipient.error_message = (
                "Recipient is no longer eligible: active contact, primary phone identity, "
                "and SMS consent are required."
            )
        else:
            recipient.error_message = (
                "Recipient is no longer eligible: active contact, "
                "verified primary Web Push identity, and push consent "
                "are required."
            )

        campaign_run.processed_recipients += 1
        campaign_run.skipped_count += 1

        finalize_campaign_run(campaign_run)
        await db.commit()

        return {
            "recipient_id": recipient.id,
            "status": "skipped",
            "message": (
                f"Recipient is no longer eligible for "
                f"{campaign.channel} delivery."
            ),
        }

    # 11. Personalize content.
    personalized_subject: str | None = None
    personalized_title: str | None = None
    personalized_data: dict[str, str] = {}

    personalized_body = personalize_content(body, contact)
    if isinstance(provider, VeevoSmsProvider) and len(personalized_body) > 800:
        raise ValueError("Veevo SMS content cannot exceed 800 characters.")

    if campaign.channel == "email":
        personalized_subject = personalize_content(
            subject,
            contact,
        )

        if not personalized_subject.strip():
            raise ValueError(
                "Personalized email subject cannot be empty."
            )

    elif campaign.channel == "push":
        personalized_title = personalize_content(
            push_title,
            contact,
        )

        if not personalized_title.strip():
            raise ValueError(
                "Personalized push title cannot be empty."
            )

        personalized_data = {
            key: personalize_content(value, contact)
            for key, value in push_data.items()
        }

    # 12. Create delivery attempt.
    attempt_number = int(
        await db.scalar(
            select(func.count(DeliveryAttempt.id)).where(
                DeliveryAttempt.organization_id == organization_id,
                DeliveryAttempt.app_id == app_id,
                DeliveryAttempt.campaign_recipient_id == recipient.id,
            )
        )
        or 0
    ) + 1

    idempotency_key = f"connectdrive-recipient-{recipient.id}"

    attempt = DeliveryAttempt(
        organization_id=organization_id,
        app_id=app_id,
        campaign_recipient_id=recipient.id,
        attempt_number=attempt_number,
        status="processing",
        provider=type(provider).__name__,
        idempotency_key=idempotency_key,
        attempted_at=now,
    )

    db.add(attempt)

    recipient.status = "sending"
    recipient.next_attempt_at = None
    campaign_run.status = "processing"

    if campaign_run.started_at is None:
        campaign_run.started_at = now

    await db.commit()

    # 13. Send through the appropriate provider.
    try:
        if campaign.channel == "email":
            if personalized_subject is None:
                raise ValueError(
                    "Email subject was not prepared."
                )

            email_provider = cast(EmailProvider, provider)

            result = await email_provider.send_email(
                recipient=recipient.recipient_address,
                subject=personalized_subject,
                body=personalized_body,
                idempotency_key=idempotency_key,
            )

        elif campaign.channel == "sms":
            sms_provider = cast(SmsProvider, provider)
            result = await sms_provider.send_sms(
                recipient=recipient.recipient_address,
                body=personalized_body,
                idempotency_key=idempotency_key,
            )

        else:
            if personalized_title is None:
                raise ValueError(
                    "Push title was not prepared."
                )

            push_provider = cast(PushProvider, provider)
            push_kwargs = {
                "token": recipient.recipient_address,
                "title": personalized_title,
                "body": personalized_body,
                "data": personalized_data,
            }

            if isinstance(push_provider, WebPushProvider):
                push_kwargs["subscription_info"] = (
                    decrypt_web_push_subscription(identity.identity_metadata)
                )

            result = await push_provider.send_push(**push_kwargs)

    except Exception as exc:
        finished_at = datetime.now(timezone.utc)

        delivery_errors = (
            EmailDeliveryError,
            PushDeliveryError,
            SmsDeliveryError,
        )

        retryable = (
            isinstance(exc, delivery_errors)
            and exc.retryable
        )

        error_code = (
            exc.error_code
            if isinstance(exc, delivery_errors)
            else "delivery_failed"
        )

        default_error_message = (
            "Email delivery failed."
            if campaign.channel == "email"
            else "SMS delivery failed."
            if campaign.channel == "sms"
            else "Push delivery failed."
        )

        error_message = (
            str(exc).strip() or default_error_message
        )[:1000]

        attempt.status = "failed"
        attempt.error_code = error_code
        attempt.error_message = error_message
        attempt.finished_at = finished_at

        # Retry temporary failures.
        if (
            retryable
            and attempt_number < MAX_DELIVERY_ATTEMPTS
        ):
            retry_at = (
                finished_at + RETRY_DELAYS[attempt_number]
            )

            attempt.next_retry_at = retry_at

            recipient.status = "pending"
            recipient.next_attempt_at = retry_at
            recipient.error_message = error_message

            await db.commit()

            return {
                "recipient_id": recipient.id,
                "status": "pending",
                "attempt_number": attempt_number,
                "next_attempt_at": retry_at,
                "message": (
                    "Temporary delivery failure. Retry scheduled."
                ),
            }
            # Reload and lock the latest campaign run before updating counters.
        campaign_run = await db.scalar(
        select(CampaignRun)
        .where(
            CampaignRun.id == campaign_run_id,
            CampaignRun.organization_id == organization_id,
            CampaignRun.app_id == app_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

        if campaign_run is None:
            raise ValueError("Campaign run not found.")

        # Permanent failure or exhausted retries.
        attempt.next_retry_at = None

        recipient.status = "failed"
        recipient.next_attempt_at = None

        if campaign.channel == "email":
            if isinstance(exc, EmailDeliveryError):
                recipient.error_message = error_message
            else:
                recipient.error_message = "Email delivery failed."
        elif campaign.channel == "sms":
            if isinstance(exc, SmsDeliveryError):
                recipient.error_message = error_message
            else:
                recipient.error_message = "SMS delivery failed."
        else:
            if isinstance(exc, PushDeliveryError):
                recipient.error_message = error_message
            else:
                recipient.error_message = "Push delivery failed."

        campaign_run.processed_recipients += 1
        campaign_run.failed_count += 1

        finalize_campaign_run(campaign_run)
        await db.commit()

        return {
            "recipient_id": recipient.id,
            "status": "failed",
            "attempt_number": attempt_number,
            "message": default_error_message,
        }

    # Reload and lock the latest campaign run before updating counters.
    campaign_run = await db.scalar(
        select(CampaignRun)
        .where(
            CampaignRun.id == campaign_run_id,
            CampaignRun.organization_id == organization_id,
            CampaignRun.app_id == app_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if campaign_run is None:
        raise ValueError("Campaign run not found.")
    
    # 14. Record successful delivery.
    finished_at = datetime.now(timezone.utc)

    recipient.status = "sent"
    recipient.provider_message_id = result.provider_message_id
    recipient.sent_at = finished_at
    recipient.next_attempt_at = None
    recipient.error_message = None

    attempt.status = "succeeded"
    attempt.provider_message_id = result.provider_message_id
    attempt.finished_at = finished_at
    attempt.next_retry_at = None

    # Make successful campaign delivery visible in the app's event feed.
    # The recipient ID provides a stable idempotency key if a worker retries
    # after the provider accepted a message but before the database commit.
    db.add(
        Event(
            organization_id=organization_id,
            app_id=app_id,
            contact_id=contact.id,
            name="campaign_message_sent",
            properties={
                "campaign_id": str(campaign.id),
                "campaign_name": campaign.name,
                "campaign_run_id": str(campaign_run.id),
                "campaign_recipient_id": str(recipient.id),
                "channel": campaign.channel,
                "provider": type(provider).__name__,
                "provider_message_id": result.provider_message_id,
            },
            source="system",
            idempotency_key=f"campaign_message_sent:{recipient.id}",
            occurred_at=finished_at,
        )
    )

    campaign_run.processed_recipients += 1
    campaign_run.sent_count += 1

    finalize_campaign_run(campaign_run)

    await db.commit()

    return {
        "recipient_id": recipient.id,
        "status": recipient.status,
        "provider_message_id": recipient.provider_message_id,
        "message": (
            f"{campaign.channel.capitalize()} processed successfully."
        ),
    }
