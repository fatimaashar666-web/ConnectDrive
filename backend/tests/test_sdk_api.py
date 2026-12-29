from uuid import uuid4

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import func, select

from app.core.config import settings
from app.core.security import create_access_token, hash_password
from app.models.consent_history import ConsentHistory
from app.models.contact_identity import ContactIdentity
from app.models.subscription import Subscription
from app.models.user import User
from app.services.web_push_crypto import decrypt_web_push_subscription


TEST_PASSWORD = "StrongTestPassword123!"


def auth_headers(user):
    token = create_access_token(
        user.id,
        email_verified=True,
        token_version=0,
    )
    return {"Authorization": f"Bearer {token}"}


async def create_sdk_context(client, db_session, key_type="public"):
    user = User(
        email=f"sdk-{uuid4().hex[:10]}@example.com",
        password_hash=hash_password(TEST_PASSWORD),
        full_name="SDK Test User",
        is_active=True,
        is_email_verified=True,
    )
    db_session.add(user)
    await db_session.flush()
    headers = auth_headers(user)

    organization_response = await client.post(
        "/api/v1/organizations",
        headers=headers,
        json={"name": f"SDK Org {uuid4().hex[:8]}"},
    )
    assert organization_response.status_code == 201
    organization_id = organization_response.json()["id"]

    app_response = await client.post(
        "/api/v1/apps",
        headers=headers,
        json={
            "organization_id": organization_id,
            "name": "SDK Test App",
            "slug": f"sdk-test-{uuid4().hex[:8]}",
        },
    )
    assert app_response.status_code == 201
    app_id = app_response.json()["id"]

    key_response = await client.post(
        f"/api/v1/apps/{app_id}/api-keys",
        params={"organization_id": organization_id},
        headers=headers,
        json={"name": "SDK key", "key_type": key_type},
    )
    assert key_response.status_code == 201

    return {
        "api_key": key_response.json()["api_key"],
        "app_id": app_id,
        "organization_id": organization_id,
    }


def registration_payload(external_id="browser-client-123456"):
    return {
        "external_id": external_id,
        "consent_granted": True,
        "subscription": {
            "endpoint": "https://push.example.test/subscription/browser-token",
            "keys": {
                "p256dh": "browser-public-key",
                "auth": "browser-auth-secret",
            },
        },
    }


@pytest.mark.asyncio
async def test_public_key_registers_encrypted_web_push_and_consent(
    client,
    db_session,
    monkeypatch,
):
    context = await create_sdk_context(client, db_session)
    monkeypatch.setattr(
        settings,
        "WEB_PUSH_ENCRYPTION_KEY",
        Fernet.generate_key().decode("ascii"),
    )

    response = await client.post(
        "/api/v1/sdk/subscriptions/register",
        headers={"X-API-Key": context["api_key"]},
        json=registration_payload(),
    )

    assert response.status_code == 200
    result = response.json()
    identity = await db_session.get(ContactIdentity, result["identity_id"])
    subscription = await db_session.get(Subscription, result["subscription_id"])
    assert identity is not None
    assert subscription is not None
    assert identity.identifier != registration_payload()["subscription"]["endpoint"]
    assert "browser-auth-secret" not in str(identity.identity_metadata)
    assert decrypt_web_push_subscription(identity.identity_metadata) == {
        "endpoint": registration_payload()["subscription"]["endpoint"],
        "keys": {
            "p256dh": "browser-public-key",
            "auth": "browser-auth-secret",
        },
    }
    assert subscription.status == "subscribed"
    assert subscription.consent_source == "browser_push_permission"
    consent_count = await db_session.scalar(
        select(func.count(ConsentHistory.id)).where(
            ConsentHistory.contact_id == result["contact_id"],
            ConsentHistory.channel == "push",
            ConsentHistory.action == "granted",
        )
    )
    assert consent_count == 1

    repeat = await client.post(
        "/api/v1/sdk/subscriptions/register",
        headers={"X-API-Key": context["api_key"]},
        json=registration_payload(),
    )
    assert repeat.status_code == 200
    assert repeat.json() == result


@pytest.mark.asyncio
async def test_secret_key_cannot_register_sdk_subscription(client, db_session):
    context = await create_sdk_context(client, db_session, key_type="secret")

    response = await client.post(
        "/api/v1/sdk/subscriptions/register",
        headers={"X-API-Key": context["api_key"]},
        json=registration_payload(),
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_sdk_subscription_registration_rejects_missing_consent(
    client,
    db_session,
):
    context = await create_sdk_context(client, db_session)
    payload = registration_payload()
    payload.pop("consent_granted")

    response = await client.post(
        "/api/v1/sdk/subscriptions/register",
        headers={"X-API-Key": context["api_key"]},
        json=payload,
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_web_push_registration_requires_a_valid_api_key(client):
    response = await client.post(
        "/api/v1/sdk/subscriptions/register",
        json=registration_payload(),
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_web_push_registration_rejects_unknown_api_key(client):
    response = await client.post(
        "/api/v1/sdk/subscriptions/register",
        headers={"X-API-Key": "cd_pub_not-a-real-key"},
        json=registration_payload(),
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_web_push_registration_requires_https_endpoint(client, db_session):
    context = await create_sdk_context(client, db_session)
    payload = registration_payload()
    payload["subscription"]["endpoint"] = "http://push.example.test/subscription/browser-token"

    response = await client.post(
        "/api/v1/sdk/subscriptions/register",
        headers={"X-API-Key": context["api_key"]},
        json=payload,
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_web_push_registration_rejects_false_consent(client, db_session):
    context = await create_sdk_context(client, db_session)
    payload = registration_payload()
    payload["consent_granted"] = False

    response = await client.post(
        "/api/v1/sdk/subscriptions/register",
        headers={"X-API-Key": context["api_key"]},
        json=payload,
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_web_push_registration_returns_503_without_encryption_key(
    client,
    db_session,
    monkeypatch,
):
    context = await create_sdk_context(client, db_session)
    monkeypatch.setattr(settings, "WEB_PUSH_ENCRYPTION_KEY", None)

    response = await client.post(
        "/api/v1/sdk/subscriptions/register",
        headers={"X-API-Key": context["api_key"]},
        json=registration_payload(),
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "Web Push subscription storage is not configured."


@pytest.mark.asyncio
async def test_same_web_push_endpoint_cannot_be_linked_to_another_contact(
    client,
    db_session,
    monkeypatch,
):
    context = await create_sdk_context(client, db_session)
    monkeypatch.setattr(
        settings,
        "WEB_PUSH_ENCRYPTION_KEY",
        Fernet.generate_key().decode("ascii"),
    )
    headers = {"X-API-Key": context["api_key"]}

    first = await client.post(
        "/api/v1/sdk/subscriptions/register",
        headers=headers,
        json=registration_payload("browser-user-one"),
    )
    second = await client.post(
        "/api/v1/sdk/subscriptions/register",
        headers=headers,
        json=registration_payload("browser-user-two"),
    )

    assert first.status_code == 200
    assert second.status_code == 409
    assert "already linked to another contact" in second.json()["detail"]


@pytest.mark.asyncio
async def test_vapid_public_key_endpoint_returns_503_when_unconfigured(
    client,
    monkeypatch,
):
    monkeypatch.setattr(settings, "WEB_PUSH_VAPID_PUBLIC_KEY", None)

    response = await client.get("/api/v1/push/vapid-public-key")

    assert response.status_code == 503
    assert response.json()["detail"] == "Web Push is not configured."
