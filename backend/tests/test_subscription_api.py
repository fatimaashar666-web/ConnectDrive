
import pytest
from uuid import uuid4

from app.core.security import hash_password, create_access_token
from app.models.user import User


BASE_URL = "/api/v1/contacts"
ORGANIZATION_URL = "/api/v1/organizations"
APP_URL = "/api/v1/apps"

TEST_PASSWORD = "StrongTestPassword123!"

CHANNELS = ["email", "push", "sms", "in_app"]


async def create_user(
    db_session,
    email="subscription-test@example.com",
):
    user = User(
        email=email,
        password_hash=hash_password(TEST_PASSWORD),
        full_name="Subscription Test User",
        is_active=True,
        is_email_verified=True,
    )
    db_session.add(user)
    await db_session.flush()
    return user


def auth_headers(user):
    token = create_access_token(
        user.id,
        email_verified=True,
        token_version=0,
    )
    return {"Authorization": f"Bearer {token}"}


async def setup_context(client, db_session, email="subscription-test@example.com"):
    user = await create_user(db_session, email=email)

    organization_response = await client.post(
        ORGANIZATION_URL,
        headers=auth_headers(user),
        json={"name": "Subscription Test Organization"},
    )
    assert organization_response.status_code == 201
    organization = organization_response.json()

    app_response = await client.post(
        APP_URL,
        headers=auth_headers(user),
        json={
            "organization_id": organization["id"],
            "name": "Subscription Test App",
            "slug": "subscription-test-app",
        },
    )
    assert app_response.status_code == 201
    app = app_response.json()

    contact_response = await client.post(
        BASE_URL,
        params={
            "organization_id": organization["id"],
            "app_id": app["id"],
        },
        headers=auth_headers(user),
        json={
            "external_id": "subscription-contact-001",
            "first_name": "Ali",
            "last_name": "Khan",
        },
    )
    assert contact_response.status_code == 201
    contact = contact_response.json()

    return user, organization, app, contact


def subscription_url(contact_id):
    return f"{BASE_URL}/{contact_id}/subscriptions"


def subscription_params(organization, app):
    return {
        "organization_id": organization["id"],
        "app_id": app["id"],
    }


async def create_subscription(
    client,
    user,
    organization,
    app,
    contact,
    channel="email",
    status="subscribed",
):
    return await client.post(
        subscription_url(contact["id"]),
        params=subscription_params(organization, app),
        headers=auth_headers(user),
        json={
            "channel": channel,
            "status": status,
            "consent_source": "website",
            "subscription_metadata": {"source": "test"},
        },
    )


@pytest.mark.asyncio
async def test_create_all_supported_subscription_channels(client, db_session):
    user, organization, app, contact = await setup_context(client, db_session)

    for channel in CHANNELS:
        response = await create_subscription(
            client,
            user,
            organization,
            app,
            contact,
            channel=channel,
        )

        assert response.status_code == 201
        data = response.json()

        assert data["channel"] == channel
        assert data["status"] == "subscribed"
        assert data["consent_source"] == "website"
        assert data["consent_at"] is not None
        assert data["unsubscribed_at"] is None
        assert data["subscription_metadata"] == {"source": "test"}


@pytest.mark.asyncio
async def test_create_unsubscribed_subscription(client, db_session):
    user, organization, app, contact = await setup_context(client, db_session)

    response = await create_subscription(
        client,
        user,
        organization,
        app,
        contact,
        channel="email",
        status="unsubscribed",
    )

    assert response.status_code == 201
    data = response.json()

    assert data["status"] == "unsubscribed"
    assert data["consent_at"] is None
    assert data["unsubscribed_at"] is None


@pytest.mark.asyncio
async def test_list_subscriptions(client, db_session):
    user, organization, app, contact = await setup_context(client, db_session)

    await create_subscription(
        client, user, organization, app, contact, channel="email"
    )
    await create_subscription(
        client, user, organization, app, contact, channel="push"
    )

    response = await client.get(
        subscription_url(contact["id"]),
        params=subscription_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 2
    assert {item["channel"] for item in data} == {"email", "push"}


@pytest.mark.asyncio
async def test_get_subscription_by_id(client, db_session):
    user, organization, app, contact = await setup_context(client, db_session)

    create_response = await create_subscription(
        client, user, organization, app, contact
    )
    subscription_id = create_response.json()["id"]

    response = await client.get(
        f"{subscription_url(contact['id'])}/{subscription_id}",
        params=subscription_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["id"] == subscription_id


@pytest.mark.asyncio
async def test_update_subscription_to_unsubscribed(client, db_session):
    user, organization, app, contact = await setup_context(client, db_session)

    create_response = await create_subscription(
        client, user, organization, app, contact
    )
    created = create_response.json()

    response = await client.patch(
        f"{subscription_url(contact['id'])}/{created['id']}",
        params=subscription_params(organization, app),
        headers=auth_headers(user),
        json={
            "status": "unsubscribed",
            "consent_source": "preference_center",
        },
    )

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "unsubscribed"
    assert data["consent_at"] == created["consent_at"]
    assert data["unsubscribed_at"] is not None


@pytest.mark.asyncio
async def test_resubscribe_clears_unsubscribed_timestamp(client, db_session):
    user, organization, app, contact = await setup_context(client, db_session)

    create_response = await create_subscription(
        client, user, organization, app, contact
    )
    subscription_id = create_response.json()["id"]

    unsubscribe_response = await client.patch(
        f"{subscription_url(contact['id'])}/{subscription_id}",
        params=subscription_params(organization, app),
        headers=auth_headers(user),
        json={"status": "unsubscribed",
              "consent_source": "preference_center"},
    )
    assert unsubscribe_response.status_code == 200
    assert unsubscribe_response.json()["unsubscribed_at"] is not None

    response = await client.patch(
        f"{subscription_url(contact['id'])}/{subscription_id}",
        params=subscription_params(organization, app),
        headers=auth_headers(user),
        json={"status": "subscribed",
              "consent_source": "website"},
    )

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "subscribed"
    assert data["consent_at"] is not None
    assert data["unsubscribed_at"] is None


@pytest.mark.asyncio
async def test_update_subscription_metadata(client, db_session):
    user, organization, app, contact = await setup_context(client, db_session)

    create_response = await create_subscription(
        client, user, organization, app, contact
    )
    subscription_id = create_response.json()["id"]

    response = await client.patch(
        f"{subscription_url(contact['id'])}/{subscription_id}",
        params=subscription_params(organization, app),
        headers=auth_headers(user),
        json={
            "consent_source": "mobile_app",
            "subscription_metadata": {"campaign": "welcome"},
        },
    )

    assert response.status_code == 200
    data = response.json()

    assert data["consent_source"] == "mobile_app"
    assert data["subscription_metadata"] == {"campaign": "welcome"}


@pytest.mark.asyncio
async def test_duplicate_channel_subscription_returns_conflict(client, db_session):
    user, organization, app, contact = await setup_context(client, db_session)

    first = await create_subscription(
        client, user, organization, app, contact, channel="email"
    )
    assert first.status_code == 201

    second = await create_subscription(
        client, user, organization, app, contact, channel="email"
    )

    assert second.status_code == 409


@pytest.mark.asyncio
async def test_invalid_channel_is_rejected(client, db_session):
    user, organization, app, contact = await setup_context(client, db_session)

    response = await create_subscription(
        client,
        user,
        organization,
        app,
        contact,
        channel="telegram",
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_invalid_status_is_rejected(client, db_session):
    user, organization, app, contact = await setup_context(client, db_session)

    response = await create_subscription(
        client,
        user,
        organization,
        app,
        contact,
        status="pending",
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_unauthenticated_user_cannot_list_subscriptions(client, db_session):
    _, organization, app, contact = await setup_context(client, db_session)

    response = await client.get(
        subscription_url(contact["id"]),
        params=subscription_params(organization, app),
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_another_user_cannot_access_subscriptions(client, db_session):
    user, organization, app, contact = await setup_context(client, db_session)

    another_user = await create_user(
        db_session,
        email="another-subscription-user@example.com",
    )

    response = await client.get(
        subscription_url(contact["id"]),
        params=subscription_params(organization, app),
        headers=auth_headers(another_user),
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_missing_subscription_returns_not_found(client, db_session):
    user, organization, app, contact = await setup_context(client, db_session)

    response = await client.get(
        f"{subscription_url(contact['id'])}/{uuid4()}",
        params=subscription_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_consent_history_tracks_grant_withdraw_and_resubscribe(
    client, db_session
):
    user, organization, app, contact = await setup_context(
        client, db_session
    )

    # Initial consent grant
    create_response = await create_subscription(
        client, user, organization, app, contact
    )
    assert create_response.status_code == 201
    subscription_id = create_response.json()["id"]

    # Withdraw consent
    unsubscribe_response = await client.patch(
        f"{subscription_url(contact['id'])}/{subscription_id}",
        params=subscription_params(organization, app),
        headers=auth_headers(user),
        json={
            "status": "unsubscribed",
            "consent_source": "preference_center",
        },
    )
    assert unsubscribe_response.status_code == 200

    # Grant consent again
    resubscribe_response = await client.patch(
        f"{subscription_url(contact['id'])}/{subscription_id}",
        params=subscription_params(organization, app),
        headers=auth_headers(user),
        json={
            "status": "subscribed",
            "consent_source": "website",
        },
    )
    assert resubscribe_response.status_code == 200

    # Retrieve consent history
    history_response = await client.get(
        f"{subscription_url(contact['id'])}/consent-history",
        params={
            **subscription_params(organization, app),
            "channel": "email",
        },
        headers=auth_headers(user),
    )

    assert history_response.status_code == 200
    history = history_response.json()

    assert len(history) == 3
    assert {item["action"] for item in history} == {
        "granted",
        "withdrawn",
    }
    assert sum(item["action"] == "granted" for item in history) == 2
    assert sum(item["action"] == "withdrawn" for item in history) == 1

    assert {
        (item["action"], item["consent_source"])
        for item in history
    } == {
        ("granted", "website"),
        ("withdrawn", "preference_center"),
    }

