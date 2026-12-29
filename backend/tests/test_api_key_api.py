
import pytest
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import select

from app.core.security import (
    create_access_token,
    hash_api_key,
    hash_password,
)
from app.models.api_key import ApiKey
from app.models.user import User


ORGANIZATION_URL = "/api/v1/organizations"
APP_URL = "/api/v1/apps"

TEST_PASSWORD = "StrongTestPassword123!"


async def create_user(
    db_session,
    email="api-key-test@example.com",
):
    user = User(
        email=email,
        password_hash=hash_password(TEST_PASSWORD),
        full_name="API Key Test User",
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

    organization_response = await client.post(
        ORGANIZATION_URL,
        headers=auth_headers(user),
        json={"name": "API Key Test Organization"},
    )
    assert organization_response.status_code == 201
    organization = organization_response.json()

    app_response = await client.post(
        APP_URL,
        headers=auth_headers(user),
        json={
            "organization_id": organization["id"],
            "name": "API Key Test App",
            "slug": f"api-key-test-{uuid4().hex[:8]}",
        },
    )
    assert app_response.status_code == 201
    app = app_response.json()

    return user, organization, app


def request_params(organization):
    return {"organization_id": organization["id"]}


def api_keys_url(app):
    return f"/api/v1/apps/{app['id']}/api-keys"


async def create_api_key(
    client,
    user,
    organization,
    app,
    name="Test API Key",
    key_type="secret",
    expires_at=None,
):
    payload = {
        "name": name,
        "key_type": key_type,
    }

    if expires_at is not None:
        payload["expires_at"] = expires_at

    return await client.post(
        api_keys_url(app),
        params=request_params(organization),
        headers=auth_headers(user),
        json=payload,
    )


@pytest.mark.asyncio
async def test_create_secret_api_key(client, db_session):
    user, organization, app = await setup_context(
        client, db_session
    )

    response = await create_api_key(
        client, user, organization, app
    )

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "Test API Key"
    assert data["key_type"] == "secret"
    assert data["status"] == "active"
    assert data["organization_id"] == organization["id"]
    assert data["app_id"] == app["id"]
    assert data["api_key"].startswith("cd_sec_")
    assert data["key_prefix"] == data["api_key"][:16]

    # The response must never expose the stored hash.
    assert "key_hash" not in data

    result = await db_session.execute(
        select(ApiKey).where(ApiKey.id == data["id"])
    )
    saved_key = result.scalar_one()

    assert saved_key.key_hash == hash_api_key(data["api_key"])
    assert saved_key.key_hash != data["api_key"]


@pytest.mark.asyncio
async def test_create_public_api_key(client, db_session):
    user, organization, app = await setup_context(
        client, db_session
    )

    response = await create_api_key(
        client,
        user,
        organization,
        app,
        key_type="public",
    )

    assert response.status_code == 201
    data = response.json()

    assert data["key_type"] == "public"
    assert data["api_key"].startswith("cd_pub_")


@pytest.mark.asyncio
async def test_create_api_key_with_expiration(client, db_session):
    user, organization, app = await setup_context(
        client, db_session
    )

    expires_at = (
        datetime.now(timezone.utc) + timedelta(days=30)
    ).isoformat()

    response = await create_api_key(
        client,
        user,
        organization,
        app,
        expires_at=expires_at,
    )

    assert response.status_code == 201
    assert response.json()["expires_at"] is not None


@pytest.mark.asyncio
async def test_reject_expired_api_key_creation(client, db_session):
    user, organization, app = await setup_context(
        client, db_session
    )

    expires_at = (
        datetime.now(timezone.utc) - timedelta(days=1)
    ).isoformat()

    response = await create_api_key(
        client,
        user,
        organization,
        app,
        expires_at=expires_at,
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_reject_invalid_api_key_type(client, db_session):
    user, organization, app = await setup_context(
        client, db_session
    )

    response = await create_api_key(
        client,
        user,
        organization,
        app,
        key_type="admin",
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_reject_empty_api_key_name(client, db_session):
    user, organization, app = await setup_context(
        client, db_session
    )

    response = await create_api_key(
        client,
        user,
        organization,
        app,
        name="   ",
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_list_api_keys_without_exposing_secrets(
    client,
    db_session,
):
    user, organization, app = await setup_context(
        client, db_session
    )

    created = await create_api_key(
        client, user, organization, app
    )
    assert created.status_code == 201

    response = await client.get(
        api_keys_url(app),
        params=request_params(organization),
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 1
    assert data[0]["name"] == "Test API Key"
    assert "api_key" not in data[0]
    assert "key_hash" not in data[0]


@pytest.mark.asyncio
async def test_get_api_key_details(client, db_session):
    user, organization, app = await setup_context(
        client, db_session
    )

    created = await create_api_key(
        client, user, organization, app
    )
    key_id = created.json()["id"]

    response = await client.get(
        f"{api_keys_url(app)}/{key_id}",
        params=request_params(organization),
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["id"] == key_id
    assert "api_key" not in response.json()
    assert "key_hash" not in response.json()


@pytest.mark.asyncio
async def test_revoke_api_key(client, db_session):
    user, organization, app = await setup_context(
        client, db_session
    )

    created = await create_api_key(
        client, user, organization, app
    )
    key_id = created.json()["id"]

    response = await client.post(
        f"{api_keys_url(app)}/{key_id}/revoke",
        params=request_params(organization),
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "revoked"
    assert response.json()["revoked_at"] is not None


@pytest.mark.asyncio
async def test_cannot_revoke_api_key_twice(client, db_session):
    user, organization, app = await setup_context(
        client, db_session
    )

    created = await create_api_key(
        client, user, organization, app
    )
    key_id = created.json()["id"]

    url = f"{api_keys_url(app)}/{key_id}/revoke"
    headers = auth_headers(user)
    params = request_params(organization)

    first_response = await client.post(
        url,
        params=params,
        headers=headers,
    )
    assert first_response.status_code == 200

    second_response = await client.post(
        url,
        params=params,
        headers=headers,
    )
    assert second_response.status_code == 409


@pytest.mark.asyncio
async def test_api_key_not_found(client, db_session):
    user, organization, app = await setup_context(
        client, db_session
    )

    response = await client.get(
        f"{api_keys_url(app)}/{uuid4()}",
        params=request_params(organization),
        headers=auth_headers(user),
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_api_key_requires_authentication(client, db_session):
    user, organization, app = await setup_context(
        client, db_session
    )

    response = await client.get(
        api_keys_url(app),
        params=request_params(organization),
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_another_user_cannot_manage_api_keys(
    client,
    db_session,
):
    user, organization, app = await setup_context(
        client, db_session
    )

    another_user = await create_user(
        db_session,
        email="another-api-key-user@example.com",
    )

    response = await client.get(
        api_keys_url(app),
        params=request_params(organization),
        headers=auth_headers(another_user),
    )

    assert response.status_code == 403
