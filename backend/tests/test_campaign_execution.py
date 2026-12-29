from uuid import uuid4
from app.services.email_provider import EmailSendResult
import pytest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock
from sqlalchemy import select
from app.core.security import hash_password, create_access_token
from app.models.campaign import Campaign
from app.models.campaign_recipient import CampaignRecipient
from app.models.campaign_run import CampaignRun
from app.models.contact import Contact
from app.models.contact_identity import ContactIdentity
from app.models.segment import Segment
from app.models.segment_rule import SegmentRule
from app.models.subscription import Subscription
from app.models.template import Template
from app.models.user import User
from app.models.organization_member import OrganizationMember
from app.models.outbox_event import OutboxEvent
from app.models.delivery_attempt import DeliveryAttempt
from app.services.campaign_delivery_service import (
    personalize_content,
    send_campaign_recipient,
)
from app.services.campaign_recipient_service import (
    create_campaign_recipients,
    get_campaign_run_recipients,
)
from app.services.campaign_execution_service import create_campaign_run
from app.services.outbox_service import publish_campaign_run_events
from app.services.web_push_provider import WebPushProvider
from app.services.web_push_crypto import encrypt_web_push_subscription
from cryptography.fernet import Fernet
from app.services.email_provider import EmailDeliveryError
import asyncio

from httpx import ASGITransport, AsyncClient

from app.main import app
from app.db.session import AsyncSessionLocal
from app.db.dependencies import get_db
from app.core.config import settings
from app.routers import campaign_run

TEST_PASSWORD = "StrongTestPassword123!"


class SuccessfulEmailProvider:
    def __init__(self):
        self.sent_messages = []

    async def send_email(
        self,
        recipient: str,
        subject: str,
        body: str,
        idempotency_key: str | None = None,
    ) -> EmailSendResult:
        self.sent_messages.append(
            {
                "recipient": recipient,
                "subject": subject,
                "body": body,
            }
        )

        return EmailSendResult(
            provider_message_id="test-provider-message-001"
        )

class FailingEmailProvider:
    async def send_email(
        self,
        recipient: str,
        subject: str,
        body: str,
        idempotency_key: str | None = None,
    ) -> EmailSendResult:
        raise RuntimeError("Simulated provider failure")

class TemporaryFailingEmailProvider:
    async def send_email(self, recipient, subject, body,idempotency_key: str | None = None):
        raise EmailDeliveryError(
            "Temporary provider outage",
            retryable=True,
            error_code="provider_unavailable",
        )


class SuccessfulAfterOneFailureProvider:
    def __init__(self):
        self.calls = 0

    async def send_email(self, recipient, subject, body,idempotency_key: str | None = None):
        self.calls += 1

        if self.calls == 1:
            raise EmailDeliveryError(
                "Temporary provider outage",
                retryable=True,
                error_code="provider_unavailable",
            )

        return EmailSendResult(
            provider_message_id="retry-success-message",
        )
    
def auth_headers(user):
    token = create_access_token(
        user.id,
        email_verified=True,
        token_version=0,
    )
    return {"Authorization": f"Bearer {token}"}


async def create_campaign_context(client, db_session):
    user = User(
        email=f"campaign-{uuid4().hex[:8]}@example.com",
        password_hash=hash_password(TEST_PASSWORD),
        full_name="Campaign Test User",
        is_active=True,
        is_email_verified=True,
    )
    db_session.add(user)
    await db_session.flush()

    headers = auth_headers(user)

    organization_response = await client.post(
        "/api/v1/organizations",
        headers=headers,
        json={"name": f"Campaign Organization {uuid4().hex[:6]}"},
    )
    assert organization_response.status_code == 201
    organization = organization_response.json()

    app_response = await client.post(
        "/api/v1/apps",
        headers=headers,
        json={
            "organization_id": organization["id"],
            "name": "Campaign Test App",
            "slug": f"campaign-test-{uuid4().hex[:8]}",
        },
    )
    assert app_response.status_code == 201
    app = app_response.json()

    contact_response = await client.post(
        "/api/v1/contacts",
        params={
            "organization_id": organization["id"],
            "app_id": app["id"],
        },
        headers=headers,
        json={
            "external_id": f"campaign-contact-{uuid4().hex[:8]}",
            "first_name": "Ali",
            "last_name": "Khan",
        },
    )
    assert contact_response.status_code == 201
    contact = contact_response.json()

    organization_id = organization["id"]
    app_id = app["id"]

    segment = Segment(
        organization_id=organization_id,
        app_id=app_id,
        name="Campaign Test Segment",
        segment_type="dynamic",
        status="active",
    )

    db_session.add(segment)
    await db_session.flush()

    segment_rule = SegmentRule(
    organization_id=organization_id,
    app_id=app_id,
    segment_id=segment.id,
    field="contact.status",
    operator="equals",
    value={"value": "active"},
    logical_group=0,
    position=0,
    )
    
    db_session.add(segment_rule)
    await db_session.flush()

    template = Template(
        organization_id=organization_id,
        app_id=app_id,
        name="Campaign Test Template",
        channel="email",
        subject="Welcome {{ first_name }}",
        content={"body": "Hello {{ full_name }}"},
        status="active",
    )

    db_session.add_all([segment, template])
    await db_session.flush()

    campaign = Campaign(
        organization_id=organization_id,
        app_id=app_id,
        name="Campaign Execution Test",
        channel="email",
        template_id=template.id,
        segment_id=segment.id,
        status="running",
    )
    db_session.add(campaign)
    await db_session.flush()

    campaign_run = CampaignRun(
        organization_id=organization_id,
        app_id=app_id,
        campaign_id=campaign.id,
        status="queued",
    )
    db_session.add(campaign_run)
    await db_session.flush()

    return {
        "user": user,
        "organization_id": organization_id,
        "app_id": app_id,
        "contact": contact,
        "segment": segment,
        "template": template,
        "campaign": campaign,
        "campaign_run": campaign_run,
    }


async def add_email_consent(
    db_session,
    organization_id,
    app_id,
    contact_id,
    email,
    status="subscribed",
    verified=True,
    primary=True,
):
    identity = ContactIdentity(
        organization_id=organization_id,
        app_id=app_id,
        contact_id=contact_id,
        channel="email",
        identifier=email,
        normalized_identifier=email.lower(),
        is_primary=primary,
        is_verified=verified,
    )

    subscription = Subscription(
        organization_id=organization_id,
        app_id=app_id,
        contact_id=contact_id,
        channel="email",
        status=status,
        consent_source="test",
    )

    db_session.add_all([identity, subscription])
    await db_session.flush()

    return subscription


async def create_recipient_snapshot(context, db_session):
    return await create_campaign_recipients(
        db=db_session,
        organization_id=context["organization_id"],
        app_id=context["app_id"],
        campaign_run_id=context["campaign_run"].id,
    )


@pytest.mark.asyncio
async def test_create_recipients_includes_only_eligible_contacts(
    client,
    db_session,
):
    context = await create_campaign_context(client, db_session)

    eligible_email = "ali@example.com"

    await add_email_consent(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["contact"]["id"],
        eligible_email,
    )

    unsubscribed_contact = Contact(
        organization_id=context["organization_id"],
        app_id=context["app_id"],
        external_id="unsubscribed-contact",
        first_name="Sara",
        last_name="Ahmed",
        status="active",
    )
    db_session.add(unsubscribed_contact)
    await db_session.flush()

    await add_email_consent(
        db_session,
        context["organization_id"],
        context["app_id"],
        unsubscribed_contact.id,
        "sara@example.com",
        status="unsubscribed",
    )

    unverified_contact = Contact(
        organization_id=context["organization_id"],
        app_id=context["app_id"],
        external_id="unverified-contact",
        first_name="Hina",
        last_name="Ali",
        status="active",
    )
    db_session.add(unverified_contact)
    await db_session.flush()

    await add_email_consent(
        db_session,
        context["organization_id"],
        context["app_id"],
        unverified_contact.id,
        "hina@example.com",
        verified=False,
    )

    created_count = await create_recipient_snapshot(
        context,
        db_session,
    )

    recipients = await get_campaign_run_recipients(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["campaign_run"].id,
    )

    assert created_count == 1
    assert len(recipients) == 1
    assert str(recipients[0].contact_id) == context["contact"]["id"]
    assert recipients[0].recipient_address == eligible_email
    assert recipients[0].status == "pending"

    await db_session.refresh(context["campaign_run"])
    assert context["campaign_run"].total_recipients == 1


@pytest.mark.asyncio
async def test_create_recipients_rejects_invalid_batch_size(
    db_session,
):
    with pytest.raises(ValueError, match="Batch size"):
        await create_campaign_recipients(
            db=db_session,
            organization_id=uuid4(),
            app_id=uuid4(),
            campaign_run_id=uuid4(),
            batch_size=0,
        )


@pytest.mark.asyncio
async def test_create_recipients_prevents_duplicate_snapshot(
    client,
    db_session,
):
    context = await create_campaign_context(client, db_session)

    await add_email_consent(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["contact"]["id"],
        "ali@example.com",
    )

    await create_recipient_snapshot(context, db_session)

    with pytest.raises(
        ValueError,
        match="Recipients have already been created",
    ):
        await create_recipient_snapshot(context, db_session)


@pytest.mark.asyncio
async def test_get_campaign_run_recipients_validates_pagination(
    client,
    db_session,
):
    context = await create_campaign_context(client, db_session)

    with pytest.raises(ValueError, match="Limit"):
        await get_campaign_run_recipients(
            db_session,
            context["organization_id"],
            context["app_id"],
            context["campaign_run"].id,
            limit=0,
        )

    with pytest.raises(ValueError, match="Offset"):
        await get_campaign_run_recipients(
            db_session,
            context["organization_id"],
            context["app_id"],
            context["campaign_run"].id,
            offset=-1,
        )


def test_personalize_content_replaces_contact_placeholders():
    contact = Contact(
        organization_id=uuid4(),
        app_id=uuid4(),
        external_id="personalization-test",
        first_name="Ali",
        last_name="Khan",
        full_name="Ali Khan",
    )

    result = personalize_content(
        "Hello {{ first_name }} {{last_name}} ({{ full_name }})",
        contact,
    )

    assert result == "Hello Ali Khan (Ali Khan)"


@pytest.mark.asyncio
async def test_send_campaign_recipient_successfully(
    client,
    db_session,
):
    context = await create_campaign_context(client, db_session)

    await add_email_consent(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["contact"]["id"],
        "ali@example.com",
    )

    await create_recipient_snapshot(context, db_session)

    recipients = await get_campaign_run_recipients(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["campaign_run"].id,
    )
    recipient = recipients[0]

    provider = SuccessfulEmailProvider()

    result = await send_campaign_recipient(
        db=db_session,
        organization_id=context["organization_id"],
        app_id=context["app_id"],
        campaign_run_id=context["campaign_run"].id,
        recipient_id=recipient.id,
        provider=provider,
    )

    assert result["status"] == "sent"
    assert result["provider_message_id"] == (
        "test-provider-message-001"
    )

    assert len(provider.sent_messages) == 1
    assert provider.sent_messages[0]["recipient"] == "ali@example.com"
    assert provider.sent_messages[0]["subject"] == "Welcome Ali"
    assert provider.sent_messages[0]["body"] == "Hello Ali Khan"

    await db_session.refresh(recipient)
    await db_session.refresh(context["campaign_run"])

    assert recipient.status == "sent"
    assert recipient.sent_at is not None
    assert context["campaign_run"].sent_count == 1
    assert context["campaign_run"].processed_recipients == 1
    assert context["campaign_run"].status == "completed"


@pytest.mark.asyncio
async def test_send_skips_recipient_when_consent_is_revoked(
    client,
    db_session,
):
    context = await create_campaign_context(client, db_session)

    subscription = await add_email_consent(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["contact"]["id"],
        "ali@example.com",
    )

    await create_recipient_snapshot(context, db_session)

    recipients = await get_campaign_run_recipients(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["campaign_run"].id,
    )
    recipient = recipients[0]

    subscription.status = "unsubscribed"
    await db_session.flush()

    provider = SuccessfulEmailProvider()

    result = await send_campaign_recipient(
        db=db_session,
        organization_id=context["organization_id"],
        app_id=context["app_id"],
        campaign_run_id=context["campaign_run"].id,
        recipient_id=recipient.id,
        provider=provider,
    )

    assert result["status"] == "skipped"
    assert provider.sent_messages == []

    await db_session.refresh(recipient)
    await db_session.refresh(context["campaign_run"])

    assert recipient.status == "skipped"
    assert recipient.error_message is not None
    assert context["campaign_run"].skipped_count == 1
    assert context["campaign_run"].processed_recipients == 1
    assert context["campaign_run"].failed_count == 0
    assert context["campaign_run"].status == "completed"


@pytest.mark.asyncio
async def test_send_marks_recipient_failed_when_provider_fails(
    client,
    db_session,
):
    context = await create_campaign_context(client, db_session)

    await add_email_consent(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["contact"]["id"],
        "ali@example.com",
    )

    await create_recipient_snapshot(context, db_session)

    recipients = await get_campaign_run_recipients(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["campaign_run"].id,
    )
    recipient = recipients[0]

    result = await send_campaign_recipient(
        db=db_session,
        organization_id=context["organization_id"],
        app_id=context["app_id"],
        campaign_run_id=context["campaign_run"].id,
        recipient_id=recipient.id,
        provider=FailingEmailProvider(),
    )

    assert result["status"] == "failed"

    await db_session.refresh(recipient)
    await db_session.refresh(context["campaign_run"])

    assert recipient.status == "failed"
    assert recipient.error_message == "Email delivery failed."
    assert context["campaign_run"].failed_count == 1
    assert context["campaign_run"].processed_recipients == 1
    assert context["campaign_run"].status == "failed"


@pytest.mark.asyncio
async def test_campaign_run_recipient_endpoints(
    client,
    db_session,
):
    context = await create_campaign_context(client, db_session)

    await add_email_consent(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["contact"]["id"],
        "ali@example.com",
    )

    headers = auth_headers(context["user"])
    params = {
        "organization_id": context["organization_id"],
        "app_id": context["app_id"],
    }
    run_id = context["campaign_run"].id

    create_response = await client.post(
        f"/api/v1/campaigns/runs/{run_id}/recipients",
        params=params,
        headers=headers,
    )

    assert create_response.status_code == 200
    assert create_response.json()["created_recipients"] == 1

    list_response = await client.get(
        f"/api/v1/campaigns/runs/{run_id}/recipients",
        params={**params, "limit": 10, "offset": 0},
        headers=headers,
    )

    assert list_response.status_code == 200
    assert len(list_response.json()) == 1
    assert list_response.json()[0]["status"] == "pending"


@pytest.mark.asyncio
async def test_campaign_run_process_empty_batch(
    client,
    db_session,
):
    context = await create_campaign_context(client, db_session)

    response = await client.post(
        f"/api/v1/campaigns/runs/{context['campaign_run'].id}/process",
        params={
            "organization_id": context["organization_id"],
            "app_id": context["app_id"],
            "batch_size": 50,
        },
        headers=auth_headers(context["user"]),
    )

    assert response.status_code == 200
    data = response.json()

    assert data["processed_in_batch"] == 0
    assert data["remaining_pending"] == 0


@pytest.mark.asyncio
async def test_campaign_run_process_rejects_invalid_batch_size(
    client,
    db_session,
):
    context = await create_campaign_context(client, db_session)

    response = await client.post(
        f"/api/v1/campaigns/runs/{context['campaign_run'].id}/process",
        params={
            "organization_id": context["organization_id"],
            "app_id": context["app_id"],
            "batch_size": 501,
        },
        headers=auth_headers(context["user"]),
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_campaign_run_send_rejects_unknown_recipient(
    client,
    db_session,
):
    context = await create_campaign_context(client, db_session)

    response = await client.post(
        (
            f"/api/v1/campaigns/runs/{context['campaign_run'].id}"
            f"/recipients/{uuid4()}/send"
        ),
        params={
            "organization_id": context["organization_id"],
            "app_id": context["app_id"],
        },
        headers=auth_headers(context["user"]),
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_campaign_run_endpoint_requires_authentication(
    client,
    db_session,
):
    context = await create_campaign_context(client, db_session)

    response = await client.post(
        f"/api/v1/campaigns/runs/{context['campaign_run'].id}/process",
        params={
            "organization_id": context["organization_id"],
            "app_id": context["app_id"],
        },
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_member_can_read_campaign_run_but_cannot_dispatch(
    client,
    db_session,
):
    context = await create_campaign_context(client, db_session)
    membership = await db_session.scalar(
        select(OrganizationMember).where(
            OrganizationMember.organization_id
            == context["organization_id"],
            OrganizationMember.user_id == context["user"].id,
        )
    )
    assert membership is not None
    membership.role = "admin"
    await db_session.flush()

    params = {
        "organization_id": context["organization_id"],
        "app_id": context["app_id"],
    }
    headers = auth_headers(context["user"])
    run_id = context["campaign_run"].id

    admin_dispatch = await client.post(
        f"/api/v1/campaigns/runs/{run_id}/process",
        params=params,
        headers=headers,
    )
    assert admin_dispatch.status_code == 200

    membership.role = "member"
    await db_session.flush()

    read_response = await client.get(
        f"/api/v1/campaigns/runs/{run_id}/recipients",
        params=params,
        headers=headers,
    )
    assert read_response.status_code == 200

    dispatch_responses = [
        await client.post(
            f"/api/v1/campaigns/{context['campaign'].id}/runs",
            params=params,
            headers=headers,
        ),
        await client.post(
            f"/api/v1/campaigns/runs/{run_id}/recipients",
            params=params,
            headers=headers,
        ),
        await client.post(
            f"/api/v1/campaigns/runs/{run_id}/recipients/{uuid4()}/send",
            params=params,
            headers=headers,
        ),
        await client.post(
            f"/api/v1/campaigns/runs/{run_id}/process",
            params=params,
            headers=headers,
        ),
    ]

    assert [response.status_code for response in dispatch_responses] == [
        403,
        403,
        403,
        403,
    ]


@pytest.mark.asyncio
async def test_campaign_run_outbox_prepares_recipients_once(
    client,
    db_session,
):
    context = await create_campaign_context(client, db_session)

    run = await create_campaign_run(
        db=db_session,
        organization_id=context["organization_id"],
        app_id=context["app_id"],
        campaign_id=context["campaign"].id,
    )
    event = await db_session.scalar(
        select(OutboxEvent).where(
            OutboxEvent.campaign_run_id == run.id,
        )
    )

    assert event is not None
    assert event.status == "pending"
    assert event.dedupe_key == f"campaign.run.created:{run.id}"

    result = await publish_campaign_run_events(db_session)
    await db_session.refresh(run)
    await db_session.refresh(event)

    assert result == {"published": 1, "failed": 0}
    assert run.recipients_created_at is not None
    assert run.total_recipients == 0
    assert event.status == "published"
    assert event.published_at is not None

    second_result = await publish_campaign_run_events(db_session)
    assert second_result == {"published": 0, "failed": 0}


@pytest.mark.asyncio
async def test_web_push_campaign_delivers_to_web_push_identity(
    client,
    db_session,
    monkeypatch,
):
    context = await create_campaign_context(client, db_session)
    monkeypatch.setattr(settings, "PUSH_PROVIDER", "webpush")
    monkeypatch.setattr(
        settings,
        "WEB_PUSH_ENCRYPTION_KEY",
        Fernet.generate_key().decode("ascii"),
    )
    context["campaign"].channel = "push"
    context["template"].channel = "push"
    context["template"].content = {
        "title": "Hello {{ first_name }}",
        "body": "Welcome {{ full_name }}",
    }
    endpoint_hash, encrypted_subscription = encrypt_web_push_subscription(
        "https://push.example.test/subscription/abc",
        {"p256dh": "test-public-key", "auth": "test-auth-key"},
    )
    identity = ContactIdentity(
        organization_id=context["organization_id"],
        app_id=context["app_id"],
        contact_id=context["contact"]["id"],
        channel="web_push",
        identifier=endpoint_hash,
        normalized_identifier=endpoint_hash,
        is_primary=True,
        is_verified=True,
        identity_metadata=encrypted_subscription,
    )
    subscription = Subscription(
        organization_id=context["organization_id"],
        app_id=context["app_id"],
        contact_id=context["contact"]["id"],
        channel="push",
        status="subscribed",
        consent_source="web-push-test",
    )
    db_session.add_all([identity, subscription])
    await db_session.flush()

    await create_campaign_recipients(
        db=db_session,
        organization_id=context["organization_id"],
        app_id=context["app_id"],
        campaign_run_id=context["campaign_run"].id,
    )
    recipients = await get_campaign_run_recipients(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["campaign_run"].id,
    )
    assert len(recipients) == 1

    sender = AsyncMock(return_value=SimpleNamespace(headers={"location": "https://push.example.test/message/1"}))
    provider = WebPushProvider(
        "private-key", "mailto:push@example.test", sender=sender
    )
    result = await send_campaign_recipient(
        db=db_session,
        organization_id=context["organization_id"],
        app_id=context["app_id"],
        campaign_run_id=context["campaign_run"].id,
        recipient_id=recipients[0].id,
        provider=provider,
    )

    assert result["status"] == "sent"
    assert result["provider_message_id"] == "https://push.example.test/message/1"
    assert sender.await_args.kwargs["subscription_info"]["keys"]["auth"] == "test-auth-key"
    assert sender.await_args.kwargs["subscription_info"]["endpoint"] == (
        "https://push.example.test/subscription/abc"
    )


@pytest.mark.asyncio
async def test_temporary_failure_schedules_retry(
    client,
    db_session,
):
    context = await create_campaign_context(client, db_session)

    await add_email_consent(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["contact"]["id"],
        "ali@example.com",
    )

    await create_recipient_snapshot(context, db_session)

    recipients = await get_campaign_run_recipients(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["campaign_run"].id,
    )
    recipient = recipients[0]

    result = await send_campaign_recipient(
        db=db_session,
        organization_id=context["organization_id"],
        app_id=context["app_id"],
        campaign_run_id=context["campaign_run"].id,
        recipient_id=recipient.id,
        provider=TemporaryFailingEmailProvider(),
    )

    await db_session.refresh(recipient)
    await db_session.refresh(context["campaign_run"])

    attempt = await db_session.scalar(
        select(DeliveryAttempt).where(
            DeliveryAttempt.campaign_recipient_id == recipient.id
        )
    )

    assert result["status"] == "pending"
    assert recipient.status == "pending"
    assert recipient.next_attempt_at is not None
    assert attempt.status == "failed"
    assert attempt.error_code == "provider_unavailable"
    assert attempt.next_retry_at is not None

    assert context["campaign_run"].processed_recipients == 0
    assert context["campaign_run"].failed_count == 0
    assert context["campaign_run"].status == "processing"


@pytest.mark.asyncio
async def test_retry_succeeds_after_temporary_failure(
    client,
    db_session,
):
    context = await create_campaign_context(client, db_session)

    await add_email_consent(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["contact"]["id"],
        "ali@example.com",
    )

    await create_recipient_snapshot(context, db_session)

    recipients = await get_campaign_run_recipients(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["campaign_run"].id,
    )
    recipient = recipients[0]

    provider = SuccessfulAfterOneFailureProvider()

    first_result = await send_campaign_recipient(
        db=db_session,
        organization_id=context["organization_id"],
        app_id=context["app_id"],
        campaign_run_id=context["campaign_run"].id,
        recipient_id=recipient.id,
        provider=provider,
    )

    assert first_result["status"] == "pending"

    # Make the retry immediately due for this test.
    recipient.next_attempt_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    await db_session.commit()

    second_result = await send_campaign_recipient(
        db=db_session,
        organization_id=context["organization_id"],
        app_id=context["app_id"],
        campaign_run_id=context["campaign_run"].id,
        recipient_id=recipient.id,
        provider=provider,
    )

    await db_session.refresh(recipient)
    await db_session.refresh(context["campaign_run"])

    attempts = await db_session.scalars(
        select(DeliveryAttempt)
        .where(
            DeliveryAttempt.campaign_recipient_id == recipient.id
        )
        .order_by(DeliveryAttempt.attempt_number)
    )

    attempts = list(attempts.all())

    assert second_result["status"] == "sent"
    assert provider.calls == 2
    assert recipient.status == "sent"
    assert len(attempts) == 2
    assert attempts[0].status == "failed"
    assert attempts[1].status == "succeeded"
    assert context["campaign_run"].processed_recipients == 1
    assert context["campaign_run"].sent_count == 1
    assert context["campaign_run"].failed_count == 0
    assert context["campaign_run"].status == "completed"


@pytest.mark.asyncio
async def test_temporary_failure_exhausts_retry_limit(
    client,
    db_session,
):
    context = await create_campaign_context(client, db_session)

    await add_email_consent(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["contact"]["id"],
        "ali@example.com",
    )

    await create_recipient_snapshot(context, db_session)

    recipients = await get_campaign_run_recipients(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["campaign_run"].id,
    )
    recipient = recipients[0]

    for expected_attempt in range(1, 4):
        if expected_attempt > 1:
            recipient.next_attempt_at = (
                datetime.now(timezone.utc) - timedelta(seconds=1)
            )
            await db_session.commit()

        result = await send_campaign_recipient(
            db=db_session,
            organization_id=context["organization_id"],
            app_id=context["app_id"],
            campaign_run_id=context["campaign_run"].id,
            recipient_id=recipient.id,
            provider=TemporaryFailingEmailProvider(),
        )

        if expected_attempt < 3:
            assert result["status"] == "pending"
        else:
            assert result["status"] == "failed"

    await db_session.refresh(recipient)
    await db_session.refresh(context["campaign_run"])

    attempts = await db_session.scalars(
        select(DeliveryAttempt).where(
            DeliveryAttempt.campaign_recipient_id == recipient.id
        )
    )

    assert len(list(attempts.all())) == 3
    assert recipient.status == "failed"
    assert recipient.next_attempt_at is None
    assert context["campaign_run"].processed_recipients == 1
    assert context["campaign_run"].failed_count == 1
    assert context["campaign_run"].status == "failed"


@pytest.mark.asyncio
async def test_recovery_retries_interrupted_resend_email(
    client,
    db_session,
):
    from app.services.campaign_batch_service import (
        recover_stuck_recipients,
    )

    context = await create_campaign_context(client, db_session)

    await add_email_consent(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["contact"]["id"],
        "ali@example.com",
    )

    await create_recipient_snapshot(context, db_session)

    recipients = await get_campaign_run_recipients(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["campaign_run"].id,
    )
    recipient = recipients[0]

    now = datetime.now(timezone.utc)

    attempt = DeliveryAttempt(
        organization_id=context["organization_id"],
        app_id=context["app_id"],
        campaign_recipient_id=recipient.id,
        attempt_number=1,
        status="processing",
        provider="ResendEmailProvider",
        idempotency_key=f"connectdrive-recipient-{recipient.id}",
        attempted_at=now - timedelta(minutes=15),
    )

    recipient.status = "sending"
    context["campaign_run"].status = "processing"

    db_session.add(attempt)
    await db_session.commit()

    result = await recover_stuck_recipients(
        db=db_session,
        organization_id=context["organization_id"],
        app_id=context["app_id"],
        campaign_run_id=context["campaign_run"].id,
        now=now,
    )

    await db_session.refresh(recipient)
    await db_session.refresh(attempt)

    assert result["recovered_for_retry"] == 1
    assert result["marked_unknown"] == 0

    assert recipient.status == "pending"
    assert recipient.next_attempt_at is not None

    assert attempt.status == "failed"
    assert attempt.error_code == "delivery_interrupted"
    assert attempt.next_retry_at is not None


@pytest.mark.asyncio
async def test_recovery_does_not_retry_unknown_provider(
    client,
    db_session,
):
    from app.services.campaign_batch_service import (
        recover_stuck_recipients,
    )

    context = await create_campaign_context(client, db_session)

    await add_email_consent(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["contact"]["id"],
        "ali@example.com",
    )

    await create_recipient_snapshot(context, db_session)

    recipients = await get_campaign_run_recipients(
        db_session,
        context["organization_id"],
        context["app_id"],
        context["campaign_run"].id,
    )
    recipient = recipients[0]

    now = datetime.now(timezone.utc)

    attempt = DeliveryAttempt(
        organization_id=context["organization_id"],
        app_id=context["app_id"],
        campaign_recipient_id=recipient.id,
        attempt_number=1,
        status="processing",
        provider="WebPushProvider",
        idempotency_key=f"connectdrive-recipient-{recipient.id}",
        attempted_at=now - timedelta(minutes=15),
    )

    recipient.status = "sending"
    context["campaign_run"].status = "processing"

    db_session.add(attempt)
    await db_session.commit()

    result = await recover_stuck_recipients(
        db=db_session,
        organization_id=context["organization_id"],
        app_id=context["app_id"],
        campaign_run_id=context["campaign_run"].id,
        now=now,
    )

    await db_session.refresh(recipient)
    await db_session.refresh(attempt)
    await db_session.refresh(context["campaign_run"])

    assert result["recovered_for_retry"] == 0
    assert result["marked_unknown"] == 1

    assert recipient.status == "failed"
    assert recipient.next_attempt_at is None

    assert attempt.status == "failed"
    assert attempt.error_code == "delivery_outcome_unknown"

    assert context["campaign_run"].failed_count == 1
    assert context["campaign_run"].processed_recipients == 1

@pytest.mark.asyncio
async def test_two_workers_process_different_recipients_concurrently(
    monkeypatch,
):
    from app.services import campaign_delivery_service as delivery
    from app.services.campaign_batch_service import process_campaign_run

    # Safety: never run this test against the normal development database.
    if "connectdrive_concurrency_test" not in settings.DATABASE_URL:
        pytest.skip("Requires connectdrive_concurrency_test database")

    class ConcurrentEmailProvider:
        def __init__(self):
            self.entered = 0
            self.both_entered = asyncio.Event()
            self.release = asyncio.Event()
            self.sent_messages = []

        async def send_email(
            self,
            recipient,
            subject,
            body,
            idempotency_key=None,
        ):
            self.entered += 1

            self.sent_messages.append(recipient)

            if self.entered == 2:
                self.both_entered.set()

            await asyncio.wait_for(
                self.release.wait(),
                timeout=15,
            )

            return EmailSendResult(
                provider_message_id=f"concurrent-test-{self.entered}"
            )

    provider = ConcurrentEmailProvider()

    monkeypatch.setattr(
        delivery.settings,
        "EMAIL_PROVIDER",
        "development",
    )
    monkeypatch.setattr(
        delivery,
        "DevelopmentEmailProvider",
        lambda: provider,
    )

    # Create and commit test data using an independent session.
    async with AsyncSessionLocal() as setup_session:

        async def override_get_db():
            yield setup_session

        app.dependency_overrides[get_db] = override_get_db

        try:
            async with AsyncClient(
                transport=ASGITransport(app=app),
                base_url="http://test",
            ) as client:

                context = await create_campaign_context(
                    client,
                    setup_session,
                )

                second_contact = Contact(
                    organization_id=context["organization_id"],
                    app_id=context["app_id"],
                    external_id=f"concurrent-{uuid4().hex}",
                    first_name="Sara",
                    last_name="Ahmed",
                    status="active",
                )

                setup_session.add(second_contact)
                await setup_session.flush()

                await add_email_consent(
                    setup_session,
                    context["organization_id"],
                    context["app_id"],
                    context["contact"]["id"],
                    "ali-concurrent@example.com",
                )

                await add_email_consent(
                    setup_session,
                    context["organization_id"],
                    context["app_id"],
                    second_contact.id,
                    "sara-concurrent@example.com",
                )

                await create_recipient_snapshot(
                    context,
                    setup_session,
                )

                campaign_run_id = context["campaign_run"].id
                organization_id = context["organization_id"]
                app_id = context["app_id"]

                await setup_session.commit()

        finally:
            app.dependency_overrides.clear()

    # Two genuinely independent database sessions.
    async with (
        AsyncSessionLocal() as worker_session_1,
        AsyncSessionLocal() as worker_session_2,
    ):
        async def run_worker(session):
            return await process_campaign_run(
                db=session,
                organization_id=organization_id,
                app_id=app_id,
                campaign_run_id=campaign_run_id,
                batch_size=1,
            )

        worker_1 = asyncio.create_task(
            run_worker(worker_session_1)
        )
        worker_2 = asyncio.create_task(
            run_worker(worker_session_2)
        )

        both_workers_reached_provider = False

        try:
            await asyncio.wait_for(
                provider.both_entered.wait(),
                timeout=10,
            )
            both_workers_reached_provider = True

        except asyncio.TimeoutError:
            pass

        finally:
            # Always release providers so workers can finish.
            provider.release.set()

        await asyncio.gather(worker_1, worker_2)

    # Verify final database results.
    async with AsyncSessionLocal() as verify_session:

        recipients_result = await verify_session.scalars(
            select(CampaignRecipient).where(
                CampaignRecipient.campaign_run_id == campaign_run_id
            )
        )
        recipients = list(recipients_result.all())

        attempts_result = await verify_session.scalars(
            select(DeliveryAttempt).where(
                DeliveryAttempt.campaign_recipient_id.in_(
                    [recipient.id for recipient in recipients]
                )
            )
        )
        attempts = list(attempts_result.all())

        campaign_run = await verify_session.get(
            CampaignRun,
            campaign_run_id,
        )

        assert campaign_run is not None

        assert both_workers_reached_provider is True

        assert provider.entered == 2
        assert len(provider.sent_messages) == 2
        assert len(set(provider.sent_messages)) == 2

        assert len(recipients) == 2
        assert all(r.status == "sent" for r in recipients)

        assert len(attempts) == 2
        assert all(a.status == "succeeded" for a in attempts)

        assert campaign_run.sent_count == 2
        assert campaign_run.processed_recipients == 2
        assert campaign_run.failed_count == 0
        assert campaign_run.status == "completed"
