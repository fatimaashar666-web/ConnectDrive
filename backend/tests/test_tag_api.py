
import pytest
from uuid import uuid4

from app.core.security import hash_password, create_access_token
from app.models.user import User


BASE_URL = "/api/v1/tags"
CONTACT_BASE_URL = "/api/v1/contacts"
ORGANIZATION_URL = "/api/v1/organizations"
APP_URL = "/api/v1/apps"

TEST_PASSWORD = "StrongTestPassword123!"


async def create_user(
    db_session,
    email="tag-test@example.com",
):
    user = User(
        email=email,
        password_hash=hash_password(TEST_PASSWORD),
        full_name="Tag Test User",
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


async def setup_tag_context(client, db_session):
    user = await create_user(db_session)

    organization_response = await client.post(
        ORGANIZATION_URL,
        headers=auth_headers(user),
        json={"name": "Tag Test Organization"},
    )
    assert organization_response.status_code == 201
    organization = organization_response.json()

    app_response = await client.post(
        APP_URL,
        headers=auth_headers(user),
        json={
            "organization_id": organization["id"],
            "name": "Tag Test App",
            "slug": "tag-test-app",
        },
    )
    assert app_response.status_code == 201
    app = app_response.json()

    return user, organization, app


def app_params(organization, app):
    return {
        "organization_id": organization["id"],
        "app_id": app["id"],
    }


async def create_tag(
    client,
    user,
    organization,
    app,
    name="VIP",
):
    return await client.post(
        BASE_URL,
        params=app_params(organization, app),
        headers=auth_headers(user),
        json={
            "name": name,
            "description": "VIP customers",
            "color": "#FF0000",
        },
    )


async def create_contact(
    client,
    user,
    organization,
    app,
):
    return await client.post(
        CONTACT_BASE_URL,
        params=app_params(organization, app),
        headers=auth_headers(user),
        json={
            "external_id": "tag-test-contact",
            "first_name": "Ali",
            "last_name": "Khan",
        },
    )


# --------------------------------------------------
# CREATE TAG
# --------------------------------------------------

@pytest.mark.asyncio
async def test_create_tag(client, db_session):
    user, organization, app = await setup_tag_context(
        client, db_session
    )

    response = await create_tag(
        client, user, organization, app
    )

    assert response.status_code == 201

    body = response.json()
    assert body["name"] == "VIP"
    assert body["description"] == "VIP customers"
    assert body["color"] == "#FF0000"
    assert body["organization_id"] == organization["id"]
    assert body["app_id"] == app["id"]


@pytest.mark.asyncio
async def test_create_tag_duplicate_name(client, db_session):
    user, organization, app = await setup_tag_context(
        client, db_session
    )

    first = await create_tag(
        client, user, organization, app, "VIP"
    )
    assert first.status_code == 201

    second = await create_tag(
        client, user, organization, app, "VIP"
    )
    assert second.status_code == 409


@pytest.mark.asyncio
async def test_create_tag_trims_name(client, db_session):
    user, organization, app = await setup_tag_context(
        client, db_session
    )

    response = await client.post(
        BASE_URL,
        params=app_params(organization, app),
        headers=auth_headers(user),
        json={"name": "  Customers  "},
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Customers"


# --------------------------------------------------
# LIST AND GET TAGS
# --------------------------------------------------

@pytest.mark.asyncio
async def test_list_tags(client, db_session):
    user, organization, app = await setup_tag_context(
        client, db_session
    )

    await create_tag(
        client, user, organization, app, "VIP"
    )
    await create_tag(
        client, user, organization, app, "Regular"
    )

    response = await client.get(
        BASE_URL,
        params=app_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


@pytest.mark.asyncio
async def test_get_tag(client, db_session):
    user, organization, app = await setup_tag_context(
        client, db_session
    )

    created = await create_tag(
        client, user, organization, app
    )
    tag_id = created.json()["id"]

    response = await client.get(
        f"{BASE_URL}/{tag_id}",
        params=app_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["id"] == tag_id


@pytest.mark.asyncio
async def test_get_tag_not_found(client, db_session):
    user, organization, app = await setup_tag_context(
        client, db_session
    )

    response = await client.get(
        f"{BASE_URL}/{uuid4()}",
        params=app_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 404


# --------------------------------------------------
# UPDATE AND DELETE TAGS
# --------------------------------------------------

@pytest.mark.asyncio
async def test_update_tag(client, db_session):
    user, organization, app = await setup_tag_context(
        client, db_session
    )

    created = await create_tag(
        client, user, organization, app
    )
    tag_id = created.json()["id"]

    response = await client.patch(
        f"{BASE_URL}/{tag_id}",
        params=app_params(organization, app),
        headers=auth_headers(user),
        json={
            "name": "Premium",
            "description": "Premium customers",
            "color": "#00FF00",
        },
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Premium"
    assert response.json()["description"] == "Premium customers"
    assert response.json()["color"] == "#00FF00"


@pytest.mark.asyncio
async def test_update_tag_duplicate_name(client, db_session):
    user, organization, app = await setup_tag_context(
        client, db_session
    )

    await create_tag(
        client, user, organization, app, "VIP"
    )
    second = await create_tag(
        client, user, organization, app, "Regular"
    )

    response = await client.patch(
        f"{BASE_URL}/{second.json()['id']}",
        params=app_params(organization, app),
        headers=auth_headers(user),
        json={"name": "VIP"},
    )

    assert response.status_code == 409


@pytest.mark.asyncio
async def test_delete_tag(client, db_session):
    user, organization, app = await setup_tag_context(
        client, db_session
    )

    created = await create_tag(
        client, user, organization, app
    )
    tag_id = created.json()["id"]

    response = await client.delete(
        f"{BASE_URL}/{tag_id}",
        params=app_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 204

    get_response = await client.get(
        f"{BASE_URL}/{tag_id}",
        params=app_params(organization, app),
        headers=auth_headers(user),
    )
    assert get_response.status_code == 404


# --------------------------------------------------
# CONTACT-TAG ASSOCIATIONS
# --------------------------------------------------

@pytest.mark.asyncio
async def test_assign_tag_to_contact(client, db_session):
    user, organization, app = await setup_tag_context(
        client, db_session
    )

    contact_response = await create_contact(
        client, user, organization, app
    )
    assert contact_response.status_code == 201
    contact_id = contact_response.json()["id"]

    tag_response = await create_tag(
        client, user, organization, app
    )
    assert tag_response.status_code == 201
    tag_id = tag_response.json()["id"]

    response = await client.post(
        f"{CONTACT_BASE_URL}/{contact_id}/tags/{tag_id}",
        params=app_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["contact_id"] == contact_id
    assert body["tag_id"] == tag_id


@pytest.mark.asyncio
async def test_list_contact_tags(client, db_session):
    user, organization, app = await setup_tag_context(
        client, db_session
    )

    contact_response = await create_contact(
        client, user, organization, app
    )
    contact_id = contact_response.json()["id"]

    first_tag = await create_tag(
        client, user, organization, app, "VIP"
    )
    second_tag = await create_tag(
        client, user, organization, app, "Regular"
    )

    for tag in (first_tag, second_tag):
        response = await client.post(
            f"{CONTACT_BASE_URL}/{contact_id}/tags/{tag.json()['id']}",
            params=app_params(organization, app),
            headers=auth_headers(user),
        )
        assert response.status_code == 201

    response = await client.get(
        f"{CONTACT_BASE_URL}/{contact_id}/tags",
        params=app_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


@pytest.mark.asyncio
async def test_assign_duplicate_tag_to_contact(
    client, db_session
):
    user, organization, app = await setup_tag_context(
        client, db_session
    )

    contact_response = await create_contact(
        client, user, organization, app
    )
    contact_id = contact_response.json()["id"]

    tag_response = await create_tag(
        client, user, organization, app
    )
    tag_id = tag_response.json()["id"]

    url = f"{CONTACT_BASE_URL}/{contact_id}/tags/{tag_id}"
    params = app_params(organization, app)
    headers = auth_headers(user)

    first = await client.post(
        url, params=params, headers=headers
    )
    assert first.status_code == 201

    second = await client.post(
        url, params=params, headers=headers
    )
    assert second.status_code == 409


@pytest.mark.asyncio
async def test_remove_tag_from_contact(client, db_session):
    user, organization, app = await setup_tag_context(
        client, db_session
    )

    contact_response = await create_contact(
        client, user, organization, app
    )
    contact_id = contact_response.json()["id"]

    tag_response = await create_tag(
        client, user, organization, app
    )
    tag_id = tag_response.json()["id"]

    url = f"{CONTACT_BASE_URL}/{contact_id}/tags/{tag_id}"
    params = app_params(organization, app)
    headers = auth_headers(user)

    assigned = await client.post(
        url, params=params, headers=headers
    )
    assert assigned.status_code == 201

    removed = await client.delete(
        url, params=params, headers=headers
    )
    assert removed.status_code == 204

    listing = await client.get(
        f"{CONTACT_BASE_URL}/{contact_id}/tags",
        params=params,
        headers=headers,
    )
    assert listing.status_code == 200
    assert listing.json() == []


@pytest.mark.asyncio
async def test_cannot_delete_assigned_tag(client, db_session):
    user, organization, app = await setup_tag_context(
        client, db_session
    )

    contact_response = await create_contact(
        client, user, organization, app
    )
    contact_id = contact_response.json()["id"]

    tag_response = await create_tag(
        client, user, organization, app
    )
    tag_id = tag_response.json()["id"]

    assigned = await client.post(
        f"{CONTACT_BASE_URL}/{contact_id}/tags/{tag_id}",
        params=app_params(organization, app),
        headers=auth_headers(user),
    )
    assert assigned.status_code == 201

    response = await client.delete(
        f"{BASE_URL}/{tag_id}",
        params=app_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 409


# --------------------------------------------------
# AUTHENTICATION AND TENANT SECURITY
# --------------------------------------------------

@pytest.mark.asyncio
async def test_list_tags_without_token(client):
    response = await client.get(
        BASE_URL,
        params={
            "organization_id": str(uuid4()),
            "app_id": str(uuid4()),
        },
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_tag_access_from_another_organization(
    client, db_session
):
    owner, organization, app = await setup_tag_context(
        client, db_session
    )

    created = await create_tag(
        client, owner, organization, app
    )
    tag_id = created.json()["id"]

    another_user = await create_user(
        db_session,
        email="another-tag-user@example.com",
    )

    response = await client.get(
        f"{BASE_URL}/{tag_id}",
        params=app_params(organization, app),
        headers=auth_headers(another_user),
    )

    assert response.status_code == 403
