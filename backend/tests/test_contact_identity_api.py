
import pytest
from uuid import uuid4
from cryptography.fernet import Fernet
from sqlalchemy import select

from app.core.security import hash_password, create_access_token
from app.models.user import User
from app.models.contact_identity import ContactIdentity
from app.core.config import settings
from app.services.web_push_crypto import decrypt_web_push_subscription


BASE_URL = "/api/v1"
TEST_PASSWORD = "StrongTestPassword123!"


async def create_user(db_session, email="identity-test@example.com"):
    user = User(
        email=email,
        password_hash=hash_password(TEST_PASSWORD),
        full_name="Identity Test User",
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


async def setup_context(client, db_session):
    user = await create_user(db_session)

    org_response = await client.post(
        f"{BASE_URL}/organizations",
        headers=auth_headers(user),
        json={"name": "Identity Test Organization"},
    )
    assert org_response.status_code == 201
    organization = org_response.json()

    app_response = await client.post(
        f"{BASE_URL}/apps",
        headers=auth_headers(user),
        json={
            "organization_id": organization["id"],
            "name": "Identity Test App",
            "slug": "identity-test-app",
        },
    )
    assert app_response.status_code == 201
    app = app_response.json()

    contact_response = await client.post(
        f"{BASE_URL}/contacts",
        params={
            "organization_id": organization["id"],
            "app_id": app["id"],
        },
        headers=auth_headers(user),
        json={
            "external_id": "identity-contact-001",
            "first_name": "Ali",
            "last_name": "Khan",
        },
    )
    assert contact_response.status_code == 201
    contact = contact_response.json()

    return user, organization, app, contact


def identity_url(contact):
    return f"{BASE_URL}/contacts/{contact['id']}/identities"


def identity_params(organization, app):
    return {
        "organization_id": organization["id"],
        "app_id": app["id"],
    }


async def add_identity(
    client,
    user,
    organization,
    app,
    contact,
    channel="email",
    identifier="ali@example.com",
    is_primary=False,
):
    return await client.post(
        identity_url(contact),
        params=identity_params(organization, app),
        headers=auth_headers(user),
        json={
            "channel": channel,
            "identifier": identifier,
            "is_primary": is_primary,
        },
    )


# --------------------------------------------------
# CREATE IDENTITIES
# --------------------------------------------------

@pytest.mark.asyncio
async def test_create_email_identity(client, db_session):
    user, org, app, contact = await setup_context(
        client, db_session
    )

    response = await add_identity(
        client, user, org, app, contact
    )

    assert response.status_code == 201

    body = response.json()
    assert body["channel"] == "email"
    assert body["identifier"] == "ali@example.com"
    assert body["normalized_identifier"] == "ali@example.com"
    assert body["is_primary"] is False
    assert body["is_verified"] is False


@pytest.mark.asyncio
async def test_email_identity_normalization(client, db_session):
    user, org, app, contact = await setup_context(
        client, db_session
    )

    response = await add_identity(
        client,
        user,
        org,
        app,
        contact,
        identifier="  ALI@EXAMPLE.COM  ",
    )

    assert response.status_code == 201
    assert response.json()["identifier"] == "ALI@EXAMPLE.COM"
    assert response.json()["normalized_identifier"] == "ali@example.com"


@pytest.mark.asyncio
async def test_phone_identity_normalization(client, db_session):
    user, org, app, contact = await setup_context(
        client, db_session
    )

    response = await add_identity(
        client,
        user,
        org,
        app,
        contact,
        channel="phone",
        identifier="+92 300-1234567",
    )

    assert response.status_code == 201
    assert response.json()["normalized_identifier"] == "+923001234567"


@pytest.mark.asyncio
async def test_web_push_identity_encrypts_subscription_data(
    client,
    db_session,
    monkeypatch,
):
    user, org, app, contact = await setup_context(client, db_session)
    monkeypatch.setattr(
        settings,
        "WEB_PUSH_ENCRYPTION_KEY",
        Fernet.generate_key().decode("ascii"),
    )
    endpoint = "https://push.example.test/subscription/secret-endpoint"
    auth_key = "sensitive-auth-key"

    response = await client.post(
        identity_url(contact),
        params=identity_params(org, app),
        headers=auth_headers(user),
        json={
            "channel": "web_push",
            "identifier": endpoint,
            "is_primary": True,
            "identity_metadata": {
                "keys": {"p256dh": "browser-public-key", "auth": auth_key}
            },
        },
    )

    assert response.status_code == 201
    identity = await db_session.scalar(
        select(ContactIdentity).where(
            ContactIdentity.id == response.json()["id"]
        )
    )
    assert identity is not None
    assert identity.identifier != endpoint
    assert "keys" not in identity.identity_metadata
    assert endpoint not in str(identity.identity_metadata)
    assert auth_key not in str(identity.identity_metadata)
    assert identity.is_verified is True
    assert decrypt_web_push_subscription(identity.identity_metadata) == {
        "endpoint": endpoint,
        "keys": {"p256dh": "browser-public-key", "auth": auth_key},
    }


@pytest.mark.asyncio
async def test_invalid_email_identity(client, db_session):
    user, org, app, contact = await setup_context(
        client, db_session
    )

    response = await add_identity(
        client,
        user,
        org,
        app,
        contact,
        identifier="not-an-email",
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_duplicate_identity_rejected(client, db_session):
    user, org, app, contact = await setup_context(
        client, db_session
    )

    first = await add_identity(
        client, user, org, app, contact
    )
    assert first.status_code == 201

    second = await add_identity(
        client,
        user,
        org,
        app,
        contact,
        identifier="ALI@EXAMPLE.COM",
    )

    assert second.status_code == 409


# --------------------------------------------------
# LIST IDENTITIES
# --------------------------------------------------

@pytest.mark.asyncio
async def test_list_contact_identities(client, db_session):
    user, org, app, contact = await setup_context(
        client, db_session
    )

    await add_identity(
        client, user, org, app, contact
    )

    await add_identity(
        client,
        user,
        org,
        app,
        contact,
        channel="phone",
        identifier="+923001234567",
    )

    response = await client.get(
        identity_url(contact),
        params=identity_params(org, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


# --------------------------------------------------
# PRIMARY IDENTITY
# --------------------------------------------------

@pytest.mark.asyncio
async def test_setting_primary_identity(client, db_session):
    user, org, app, contact = await setup_context(
        client, db_session
    )

    created = await add_identity(
        client,
        user,
        org,
        app,
        contact,
        is_primary=False,
    )
    identity_id = created.json()["id"]

    response = await client.patch(
        f"{identity_url(contact)}/{identity_id}/primary",
        params=identity_params(org, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["is_primary"] is True


@pytest.mark.asyncio
async def test_new_primary_replaces_previous_primary(
    client, db_session
):
    user, org, app, contact = await setup_context(
        client, db_session
    )

    first = await add_identity(
        client,
        user,
        org,
        app,
        contact,
        identifier="first@example.com",
        is_primary=True,
    )
    assert first.status_code == 201

    second = await add_identity(
        client,
        user,
        org,
        app,
        contact,
        identifier="second@example.com",
        is_primary=True,
    )
    assert second.status_code == 201

    response = await client.get(
        identity_url(contact),
        params=identity_params(org, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 200

    identities = response.json()
    assert len(identities) == 2

    primary_identities = [
        item for item in identities if item["is_primary"]
    ]

    assert len(primary_identities) == 1
    assert primary_identities[0]["id"] == second.json()["id"]


# --------------------------------------------------
# DELETE IDENTITY
# --------------------------------------------------

@pytest.mark.asyncio
async def test_delete_identity(client, db_session):
    user, org, app, contact = await setup_context(
        client, db_session
    )

    created = await add_identity(
        client, user, org, app, contact
    )
    identity_id = created.json()["id"]

    response = await client.delete(
        f"{identity_url(contact)}/{identity_id}",
        params=identity_params(org, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 204

    listing = await client.get(
        identity_url(contact),
        params=identity_params(org, app),
        headers=auth_headers(user),
    )

    assert listing.status_code == 200
    assert listing.json() == []


@pytest.mark.asyncio
async def test_delete_identity_not_found(client, db_session):
    user, org, app, contact = await setup_context(
        client, db_session
    )

    response = await client.delete(
        f"{identity_url(contact)}/{uuid4()}",
        params=identity_params(org, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 404


# --------------------------------------------------
# AUTHENTICATION AND TENANT SECURITY
# --------------------------------------------------

@pytest.mark.asyncio
async def test_list_identities_without_token(client, db_session):
    user, org, app, contact = await setup_context(
        client, db_session
    )

    response = await client.get(
        identity_url(contact),
        params=identity_params(org, app),
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_identity_access_from_another_organization(
    client, db_session
):
    owner, org, app, contact = await setup_context(
        client, db_session
    )

    await add_identity(
        client, owner, org, app, contact
    )

    another_user = await create_user(
        db_session,
        email="identity-outsider@example.com",
    )

    response = await client.get(
        identity_url(contact),
        params=identity_params(org, app),
        headers=auth_headers(another_user),
    )

    assert response.status_code == 403
