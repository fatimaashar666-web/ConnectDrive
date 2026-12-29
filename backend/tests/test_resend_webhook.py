
import base64
import time
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.models.campaign_recipient import CampaignRecipient
from app.models.campaign_run import CampaignRun
from app.models.subscription import Subscription
from app.services.resend_webhook_service import process_resend_event

from test_campaign_execution import (
    add_email_consent,
    create_campaign_context,
    create_recipient_snapshot,
)


async def create_sent_recipient(client, db_session):
    context = await create_campaign_context(client, db_session)

    subscription = await add_email_consent(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["contact"]["id"],
        "webhook-test@example.com",
    )

    await create_recipient_snapshot(context, db_session)

    recipient = await db_session.scalar(
        select(CampaignRecipient).where(
            CampaignRecipient.campaign_run_id
            == context["campaign_run"].id
        )
    )

    assert recipient is not None

    recipient.status = "sent"
    recipient.provider_message_id = f"resend-{uuid4()}"

    await db_session.flush()

    return context, recipient, subscription


@pytest.mark.asyncio
async def test_bounced_event_marks_recipient_failed(
    client,
    db_session,
):
    context, recipient, _ = await create_sent_recipient(
        client,
        db_session,
    )

    result = await process_resend_event(
        db_session,
        webhook_id=str(uuid4()),
        payload={
            "type": "email.bounced",
            "data": {
                "email_id": recipient.provider_message_id,
                "bounce": {
                    "type": "hard",
                    "message": "Mailbox does not exist.",
                },
            },
        },
    )

    await db_session.refresh(recipient)
    await db_session.refresh(context["campaign_run"])

    assert result == "processed"
    assert recipient.status == "failed"
    assert recipient.error_message == "Mailbox does not exist."
    assert context["campaign_run"].failed_count == 1


@pytest.mark.asyncio
async def test_complaint_unsubscribes_email_subscription(
    client,
    db_session,
):
    context, recipient, subscription = await create_sent_recipient(
        client,
        db_session,
    )

    result = await process_resend_event(
        db_session,
        webhook_id=str(uuid4()),
        payload={
            "type": "email.complained",
            "data": {
                "email_id": recipient.provider_message_id,
            },
        },
    )

    await db_session.refresh(subscription)

    assert result == "processed"
    assert subscription.status == "unsubscribed"
    assert subscription.consent_source == "resend_complaint"
    assert subscription.unsubscribed_at is not None


@pytest.mark.asyncio
async def test_complaint_creates_unsubscribed_record_if_missing(
    client,
    db_session,
):
    context, recipient, subscription = await create_sent_recipient(
        client,
        db_session,
    )

    await db_session.delete(subscription)
    await db_session.flush()

    result = await process_resend_event(
        db_session,
        webhook_id=str(uuid4()),
        payload={
            "type": "email.complained",
            "data": {
                "email_id": recipient.provider_message_id,
            },
        },
    )

    created_subscription = await db_session.scalar(
        select(Subscription).where(
            Subscription.organization_id == context["organization_id"],
            Subscription.app_id == context["app_id"],
            Subscription.contact_id == recipient.contact_id,
            Subscription.channel == "email",
        )
    )

    assert result == "processed"
    assert created_subscription is not None
    assert created_subscription.status == "unsubscribed"
    assert created_subscription.consent_source == "resend_complaint"


@pytest.mark.asyncio
async def test_duplicate_webhook_event_is_not_processed_twice(
    client,
    db_session,
):
    context, recipient, _ = await create_sent_recipient(
        client,
        db_session,
    )

    webhook_id = str(uuid4())

    payload = {
        "type": "email.bounced",
        "data": {
            "email_id": recipient.provider_message_id,
            "bounce": {
                "type": "hard",
                "message": "Mailbox does not exist.",
            },
        },
    }

    first_result = await process_resend_event(
        db_session,
        webhook_id=webhook_id,
        payload=payload,
    )

    second_result = await process_resend_event(
        db_session,
        webhook_id=webhook_id,
        payload=payload,
    )

    await db_session.refresh(context["campaign_run"])

    assert first_result == "processed"
    assert second_result == "duplicate"
    assert context["campaign_run"].failed_count == 1


@pytest.mark.asyncio
async def test_invalid_webhook_signature_returns_401(
    client,
    monkeypatch,
):
    secret = base64.b64encode(b"test-webhook-secret").decode()

    monkeypatch.setattr(
        settings,
        "RESEND_WEBHOOK_SECRET",
        f"whsec_{secret}",
    )

    response = await client.post(
        "/api/v1/webhooks/resend",
        content='{"type":"email.delivered","data":{}}',
        headers={
            "svix-id": str(uuid4()),
            "svix-timestamp": str(int(time.time())),
            "svix-signature": "v1,invalid-signature",
        },
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_missing_webhook_secret_returns_503(
    client,
    monkeypatch,
):
    monkeypatch.setattr(
        settings,
        "RESEND_WEBHOOK_SECRET",
        None,
    )

    response = await client.post(
        "/api/v1/webhooks/resend",
        content='{"type":"email.delivered","data":{}}',
    )

    assert response.status_code == 503
