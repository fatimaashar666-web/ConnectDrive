
import pytest

from app.core.security import hash_password, create_access_token
from app.models.user import User
from app.models.organization_member import OrganizationMember


BASE_URL = "/api/v1/apps"
ORGANIZATION_URL = "/api/v1/organizations"
TEST_PASSWORD = "StrongTestPassword123!"


async def create_user(
    db_session,
    email="app-test@example.com",
):
    user = User(
        email=email,
        password_hash=hash_password(TEST_PASSWORD),
        full_name="App Test User",
        is_active=True,
        is_email_verified=True,
    )

    db_session.add(user)
    await db_session.flush()

    return user


def auth_headers(user):
    token = create_access_token(user.id, email_verified=True, token_version=0)

    return {
        "Authorization": f"Bearer {token}"
    }


async def create_organization(client, user):
    response = await client.post(
        ORGANIZATION_URL,
        headers=auth_headers(user),
        json={
            "name": "App Test Organization",
        },
    )

    assert response.status_code == 201

    return response.json()


async def create_test_app(
    client,
    user,
    organization_id,
    name="Test App",
    slug="test-app",
):
    response = await client.post(
        BASE_URL,
        headers=auth_headers(user),
        json={
            "organization_id": organization_id,
            "name": name,
            "slug": slug,
            "description": "App created for API testing",
        },
    )

    return response


# --------------------------------------------------
# CREATE APP
# --------------------------------------------------

@pytest.mark.asyncio
async def test_create_app(client, db_session):
    user = await create_user(db_session)
    organization = await create_organization(client, user)

    response = await create_test_app(
        client,
        user,
        organization["id"],
    )

    assert response.status_code == 201

    body = response.json()

    assert body["name"] == "Test App"
    assert body["slug"] == "test-app"
    assert body["status"] == "active"
    assert body["organization_id"] == organization["id"]

    # Creator must come from the authenticated user.
    assert body["created_by_user_id"] == str(user.id)


@pytest.mark.asyncio
async def test_create_app_trims_name_and_normalizes_slug(
    client,
    db_session,
):
    user = await create_user(db_session)
    organization = await create_organization(client, user)

    response = await create_test_app(
        client,
        user,
        organization["id"],
        name="  My Website  ",
        slug="  My-Website  ",
    )

    assert response.status_code == 201

    body = response.json()

    assert body["name"] == "My Website"
    assert body["slug"] == "my-website"


@pytest.mark.asyncio
async def test_create_app_rejects_blank_name(
    client,
    db_session,
):
    user = await create_user(db_session)
    organization = await create_organization(client, user)

    response = await client.post(
        BASE_URL,
        headers=auth_headers(user),
        json={
            "organization_id": organization["id"],
            "name": "   ",
            "slug": "valid-slug",
        },
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_app_rejects_blank_slug(
    client,
    db_session,
):
    user = await create_user(db_session)
    organization = await create_organization(client, user)

    response = await client.post(
        BASE_URL,
        headers=auth_headers(user),
        json={
            "organization_id": organization["id"],
            "name": "Valid App",
            "slug": "   ",
        },
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_app_duplicate_slug(
    client,
    db_session,
):
    user = await create_user(db_session)
    organization = await create_organization(client, user)

    first_response = await create_test_app(
        client,
        user,
        organization["id"],
    )

    assert first_response.status_code == 201

    second_response = await create_test_app(
        client,
        user,
        organization["id"],
        name="Another App",
        slug="test-app",
    )

    assert second_response.status_code == 422


# --------------------------------------------------
# LIST AND GET APPS
# --------------------------------------------------

@pytest.mark.asyncio
async def test_list_apps(client, db_session):
    user = await create_user(db_session)
    organization = await create_organization(client, user)

    await create_test_app(
        client,
        user,
        organization["id"],
    )

    response = await client.get(
        BASE_URL,
        params={
            "organization_id": organization["id"],
        },
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["slug"] == "test-app"


@pytest.mark.asyncio
async def test_get_app(client, db_session):
    user = await create_user(db_session)
    organization = await create_organization(client, user)

    create_response = await create_test_app(
        client,
        user,
        organization["id"],
    )

    app_id = create_response.json()["id"]

    response = await client.get(
        f"{BASE_URL}/{app_id}",
        params={
            "organization_id": organization["id"],
        },
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["id"] == app_id


@pytest.mark.asyncio
async def test_get_app_not_found(client, db_session):
    from uuid import uuid4

    user = await create_user(db_session)
    organization = await create_organization(client, user)

    response = await client.get(
        f"{BASE_URL}/{uuid4()}",
        params={
            "organization_id": organization["id"],
        },
        headers=auth_headers(user),
    )

    assert response.status_code == 404


# --------------------------------------------------
# UPDATE APP
# --------------------------------------------------

@pytest.mark.asyncio
async def test_update_app(client, db_session):
    user = await create_user(db_session)
    organization = await create_organization(client, user)

    create_response = await create_test_app(
        client,
        user,
        organization["id"],
    )

    app_id = create_response.json()["id"]

    response = await client.patch(
        f"{BASE_URL}/{app_id}",
        params={
            "organization_id": organization["id"],
        },
        headers=auth_headers(user),
        json={
            "name": "Updated App Name",
        },
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated App Name"


@pytest.mark.asyncio
async def test_update_app_empty_payload(
    client,
    db_session,
):
    user = await create_user(db_session)
    organization = await create_organization(client, user)

    create_response = await create_test_app(
        client,
        user,
        organization["id"],
    )

    app_id = create_response.json()["id"]

    response = await client.patch(
        f"{BASE_URL}/{app_id}",
        params={
            "organization_id": organization["id"],
        },
        headers=auth_headers(user),
        json={},
    )

    assert response.status_code == 422


# --------------------------------------------------
# APP STATUS
# --------------------------------------------------

@pytest.mark.asyncio
async def test_change_app_status(client, db_session):
    user = await create_user(db_session)
    organization = await create_organization(client, user)

    create_response = await create_test_app(
        client,
        user,
        organization["id"],
    )

    app_id = create_response.json()["id"]

    response = await client.patch(
        f"{BASE_URL}/{app_id}/status",
        params={
            "organization_id": organization["id"],
        },
        headers=auth_headers(user),
        json={
            "status": "paused",
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "paused"


@pytest.mark.asyncio
async def test_archive_app(client, db_session):
    user = await create_user(db_session)
    organization = await create_organization(client, user)

    create_response = await create_test_app(
        client,
        user,
        organization["id"],
    )

    app_id = create_response.json()["id"]

    response = await client.patch(
        f"{BASE_URL}/{app_id}/status",
        params={
            "organization_id": organization["id"],
        },
        headers=auth_headers(user),
        json={
            "status": "archived",
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "archived"


# --------------------------------------------------
# AUTHENTICATION
# --------------------------------------------------

@pytest.mark.asyncio
async def test_list_apps_without_token(client):
    response = await client.get(
        BASE_URL,
        params={
            "organization_id": "00000000-0000-0000-0000-000000000001",
        },
    )

    assert response.status_code == 401


