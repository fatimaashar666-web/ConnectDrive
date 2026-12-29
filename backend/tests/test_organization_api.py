import pytest
from sqlalchemy import select

from app.core.security import hash_password, create_access_token
from app.models.user import User
from app.models.organization import Organization
from app.models.organization_member import OrganizationMember


BASE_URL = "/api/v1/organizations"
TEST_PASSWORD = "StrongTestPassword123!"


async def create_user(
    db_session,
    email="organization-test@example.com",
):
    user = User(
        email=email,
        password_hash=hash_password(TEST_PASSWORD),
        full_name="Organization Test User",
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


# --------------------------------------------------
# CREATE ORGANIZATION
# --------------------------------------------------

@pytest.mark.asyncio
async def test_create_organization(client, db_session):
    user = await create_user(db_session)

    response = await client.post(
        BASE_URL,
        headers=auth_headers(user),
        json={
            "name": "My Test Organization",
        },
    )

    assert response.status_code == 201

    body = response.json()

    assert body["name"] == "My Test Organization"
    assert body["slug"] == "my-test-organization"
    assert body["status"] == "active"
    assert body["role"] == "owner"
    assert body["created_by_user_id"] == str(user.id)

    membership = await db_session.scalar(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == body["id"],
            OrganizationMember.user_id == user.id,
        )
    )

    assert membership is not None
    assert membership.role == "owner"
    assert membership.status == "active"


@pytest.mark.asyncio
async def test_create_organization_with_custom_slug(
    client,
    db_session,
):
    user = await create_user(
        db_session,
        email="custom-slug@example.com",
    )

    response = await client.post(
        BASE_URL,
        headers=auth_headers(user),
        json={
            "name": "Custom Organization",
            "slug": "  CUSTOM Slug  ",
        },
    )

    assert response.status_code == 201
    assert response.json()["slug"] == "custom-slug"


@pytest.mark.asyncio
async def test_create_organization_duplicate_slug(
    client,
    db_session,
):
    first_user = await create_user(
        db_session,
        email="first-org@example.com",
    )

    second_user = await create_user(
        db_session,
        email="second-org@example.com",
    )

    first_response = await client.post(
        BASE_URL,
        headers=auth_headers(first_user),
        json={
            "name": "First Organization",
            "slug": "shared-slug",
        },
    )

    assert first_response.status_code == 201

    second_response = await client.post(
        BASE_URL,
        headers=auth_headers(second_user),
        json={
            "name": "Second Organization",
            "slug": "shared-slug",
        },
    )

    assert second_response.status_code == 409


@pytest.mark.asyncio
async def test_create_organization_invalid_name(
    client,
    db_session,
):
    user = await create_user(
        db_session,
        email="invalid-name@example.com",
    )

    response = await client.post(
        BASE_URL,
        headers=auth_headers(user),
        json={
            "name": " ",
        },
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_organization_invalid_slug(
    client,
    db_session,
):
    user = await create_user(
        db_session,
        email="invalid-slug@example.com",
    )

    response = await client.post(
        BASE_URL,
        headers=auth_headers(user),
        json={
            "name": "Invalid Slug Organization",
            "slug": "!!!",
        },
    )

    assert response.status_code == 422


# --------------------------------------------------
# LIST ORGANIZATIONS
# --------------------------------------------------

@pytest.mark.asyncio
async def test_list_organizations(client, db_session):
    user = await create_user(
        db_session,
        email="list-orgs@example.com",
    )

    create_response = await client.post(
        BASE_URL,
        headers=auth_headers(user),
        json={
            "name": "Listed Organization",
        },
    )

    assert create_response.status_code == 201

    response = await client.get(
        BASE_URL,
        headers=auth_headers(user),
    )

    assert response.status_code == 200

    body = response.json()

    assert len(body) == 1
    assert body[0]["name"] == "Listed Organization"
    assert body[0]["role"] == "owner"


# --------------------------------------------------
# GET ORGANIZATION DETAILS
# --------------------------------------------------

@pytest.mark.asyncio
async def test_get_organization(client, db_session):
    user = await create_user(
        db_session,
        email="get-org@example.com",
    )

    create_response = await client.post(
        BASE_URL,
        headers=auth_headers(user),
        json={
            "name": "Get Organization",
        },
    )

    organization_id = create_response.json()["id"]

    response = await client.get(
        f"{BASE_URL}/{organization_id}",
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["id"] == organization_id
    assert response.json()["role"] == "owner"


@pytest.mark.asyncio
async def test_get_organization_not_a_member(
    client,
    db_session,
):
    owner = await create_user(
        db_session,
        email="organization-owner@example.com",
    )

    other_user = await create_user(
        db_session,
        email="organization-outsider@example.com",
    )

    create_response = await client.post(
        BASE_URL,
        headers=auth_headers(owner),
        json={
            "name": "Private Organization",
        },
    )

    organization_id = create_response.json()["id"]

    response = await client.get(
        f"{BASE_URL}/{organization_id}",
        headers=auth_headers(other_user),
    )

    assert response.status_code == 404


# --------------------------------------------------
# UPDATE ORGANIZATION
# --------------------------------------------------

@pytest.mark.asyncio
async def test_update_organization(client, db_session):
    user = await create_user(
        db_session,
        email="update-org@example.com",
    )

    create_response = await client.post(
        BASE_URL,
        headers=auth_headers(user),
        json={
            "name": "Old Organization Name",
        },
    )

    organization_id = create_response.json()["id"]

    response = await client.patch(
        f"{BASE_URL}/{organization_id}",
        headers=auth_headers(user),
        json={
            "name": "  Updated Organization  ",
            "slug": "UPDATED Slug",
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["name"] == "Updated Organization"
    assert body["slug"] == "updated-slug"


@pytest.mark.asyncio
async def test_update_organization_empty_payload(
    client,
    db_session,
):
    user = await create_user(
        db_session,
        email="empty-update@example.com",
    )

    create_response = await client.post(
        BASE_URL,
        headers=auth_headers(user),
        json={
            "name": "Empty Update Organization",
        },
    )

    organization_id = create_response.json()["id"]

    response = await client.patch(
        f"{BASE_URL}/{organization_id}",
        headers=auth_headers(user),
        json={},
    )

    assert response.status_code == 400


# --------------------------------------------------
# SUSPEND ORGANIZATION
# --------------------------------------------------

@pytest.mark.asyncio
async def test_suspend_organization(client, db_session):
    user = await create_user(
        db_session,
        email="suspend-org@example.com",
    )

    create_response = await client.post(
        BASE_URL,
        headers=auth_headers(user),
        json={
            "name": "Suspend Organization",
        },
    )

    organization_id = create_response.json()["id"]

    response = await client.post(
        f"{BASE_URL}/{organization_id}/suspend",
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "suspended"


# --------------------------------------------------
# REACTIVATE ORGANIZATION
# --------------------------------------------------

@pytest.mark.asyncio
async def test_reactivate_organization(client, db_session):
    user = await create_user(
        db_session,
        email="reactivate-org@example.com",
    )

    create_response = await client.post(
        BASE_URL,
        headers=auth_headers(user),
        json={
            "name": "Reactivate Organization",
        },
    )

    organization_id = create_response.json()["id"]

    suspend_response = await client.post(
        f"{BASE_URL}/{organization_id}/suspend",
        headers=auth_headers(user),
    )

    assert suspend_response.status_code == 200

    response = await client.post(
        f"{BASE_URL}/{organization_id}/reactivate",
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "active"


# --------------------------------------------------
# AUTHENTICATION
# --------------------------------------------------

@pytest.mark.asyncio
async def test_list_organizations_without_token(client):
    response = await client.get(BASE_URL)

    assert response.status_code == 401


