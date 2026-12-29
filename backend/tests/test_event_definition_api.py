
import pytest
from uuid import uuid4

from app.core.security import hash_password, create_access_token
from app.models.user import User


ORGANIZATION_URL = "/api/v1/organizations"
APP_URL = "/api/v1/apps"
DEFINITION_URL = "/api/v1/event-definitions"

TEST_PASSWORD = "StrongTestPassword123!"


async def create_user(
    db_session,
    email="event-definition-test@example.com",
):
    user = User(
        email=email,
        password_hash=hash_password(TEST_PASSWORD),
        full_name="Event Definition Test User",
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
        json={"name": "Event Definition Test Organization"},
    )
    assert organization_response.status_code == 201
    organization = organization_response.json()

    app_response = await client.post(
        APP_URL,
        headers=auth_headers(user),
        json={
            "organization_id": organization["id"],
            "name": "Event Definition Test App",
            "slug": "event-definition-test-app",
        },
    )
    assert app_response.status_code == 201
    app = app_response.json()

    return user, organization, app


def request_params(organization, app):
    return {
        "organization_id": organization["id"],
        "app_id": app["id"],
    }


async def create_definition(
    client,
    user,
    organization,
    app,
    name="product_viewed",
    **extra,
):
    payload = {
        "name": name,
        "description": "A customer viewed a product.",
        "properties_schema": {
            "product_id": {"type": "string"},
            "price": {"type": "number"},
        },
    }
    payload.update(extra)

    return await client.post(
        DEFINITION_URL,
        params=request_params(organization, app),
        headers=auth_headers(user),
        json=payload,
    )


@pytest.mark.asyncio
async def test_create_event_definition(client, db_session):
    user, organization, app = await setup_context(
        client, db_session
    )

    response = await create_definition(
        client, user, organization, app
    )

    assert response.status_code == 201
    data = response.json()

    assert data["name"] == "product_viewed"
    assert data["description"] == "A customer viewed a product."
    assert data["properties_schema"]["product_id"]["type"] == "string"
    assert data["status"] == "active"
    assert data["organization_id"] == organization["id"]
    assert data["app_id"] == app["id"]
    assert data["created_by_user_id"] == str(user.id)


@pytest.mark.asyncio
async def test_list_event_definitions(client, db_session):
    user, organization, app = await setup_context(
        client, db_session
    )

    first = await create_definition(
        client, user, organization, app,
        name="product_viewed",
    )
    second = await create_definition(
        client, user, organization, app,
        name="cart_abandoned",
    )

    assert first.status_code == 201
    assert second.status_code == 201

    response = await client.get(
        DEFINITION_URL,
        params=request_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 2
    assert {item["name"] for item in data} == {
        "product_viewed",
        "cart_abandoned",
    }


@pytest.mark.asyncio
async def test_get_event_definition(client, db_session):
    user, organization, app = await setup_context(
        client, db_session
    )

    create_response = await create_definition(
        client, user, organization, app
    )
    definition_id = create_response.json()["id"]

    response = await client.get(
        f"{DEFINITION_URL}/{definition_id}",
        params=request_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["id"] == definition_id


@pytest.mark.asyncio
async def test_update_event_definition(client, db_session):
    user, organization, app = await setup_context(
        client, db_session
    )

    create_response = await create_definition(
        client, user, organization, app
    )
    definition_id = create_response.json()["id"]

    response = await client.patch(
        f"{DEFINITION_URL}/{definition_id}",
        params=request_params(organization, app),
        headers=auth_headers(user),
        json={
            "name": "product_details_viewed",
            "description": "Updated description.",
            "properties_schema": {
                "product_id": {"type": "string"},
                "category": {"type": "string"},
            },
        },
    )

    assert response.status_code == 200
    data = response.json()

    assert data["name"] == "product_details_viewed"
    assert data["description"] == "Updated description."
    assert "category" in data["properties_schema"]


@pytest.mark.asyncio
async def test_clear_event_definition_description(client, db_session):
    user, organization, app = await setup_context(
        client, db_session
    )

    create_response = await create_definition(
        client, user, organization, app
    )
    definition_id = create_response.json()["id"]

    response = await client.patch(
        f"{DEFINITION_URL}/{definition_id}",
        params=request_params(organization, app),
        headers=auth_headers(user),
        json={"description": None},
    )

    assert response.status_code == 200
    assert response.json()["description"] is None


@pytest.mark.asyncio
async def test_archive_event_definition(client, db_session):
    user, organization, app = await setup_context(
        client, db_session
    )

    create_response = await create_definition(
        client, user, organization, app
    )
    definition_id = create_response.json()["id"]

    response = await client.post(
        f"{DEFINITION_URL}/{definition_id}/archive",
        params=request_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "archived"


@pytest.mark.asyncio
async def test_archived_definition_not_in_default_list(
    client, db_session
):
    user, organization, app = await setup_context(
        client, db_session
    )

    create_response = await create_definition(
        client, user, organization, app
    )
    definition_id = create_response.json()["id"]

    archive_response = await client.post(
        f"{DEFINITION_URL}/{definition_id}/archive",
        params=request_params(organization, app),
        headers=auth_headers(user),
    )
    assert archive_response.status_code == 200

    default_list = await client.get(
        DEFINITION_URL,
        params=request_params(organization, app),
        headers=auth_headers(user),
    )

    assert default_list.status_code == 200
    assert default_list.json() == []

    archived_list = await client.get(
        DEFINITION_URL,
        params={
            **request_params(organization, app),
            "status": "archived",
        },
        headers=auth_headers(user),
    )

    assert archived_list.status_code == 200
    assert len(archived_list.json()) == 1


@pytest.mark.asyncio
async def test_duplicate_definition_name_returns_conflict(
    client, db_session
):
    user, organization, app = await setup_context(
        client, db_session
    )

    first = await create_definition(
        client, user, organization, app,
        name="purchase_completed",
    )
    assert first.status_code == 201

    second = await create_definition(
        client, user, organization, app,
        name="purchase_completed",
    )

    assert second.status_code == 409


@pytest.mark.asyncio
async def test_empty_update_is_rejected(client, db_session):
    user, organization, app = await setup_context(
        client, db_session
    )

    create_response = await create_definition(
        client, user, organization, app
    )
    definition_id = create_response.json()["id"]

    response = await client.patch(
        f"{DEFINITION_URL}/{definition_id}",
        params=request_params(organization, app),
        headers=auth_headers(user),
        json={},
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_invalid_definition_name_is_rejected(
    client, db_session
):
    user, organization, app = await setup_context(
        client, db_session
    )

    response = await create_definition(
        client, user, organization, app,
        name="",
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_unauthenticated_user_cannot_list_definitions(
    client, db_session
):
    _, organization, app = await setup_context(
        client, db_session
    )

    response = await client.get(
        DEFINITION_URL,
        params=request_params(organization, app),
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_another_user_cannot_access_definitions(
    client, db_session
):
    _, organization, app = await setup_context(
        client, db_session
    )

    another_user = await create_user(
        db_session,
        email="another-event-definition-user@example.com",
    )

    response = await client.get(
        DEFINITION_URL,
        params=request_params(organization, app),
        headers=auth_headers(another_user),
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_missing_definition_returns_not_found(
    client, db_session
):
    user, organization, app = await setup_context(
        client, db_session
    )

    response = await client.get(
        f"{DEFINITION_URL}/{uuid4()}",
        params=request_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_archived_definition_cannot_be_updated(
    client, db_session
):
    user, organization, app = await setup_context(
        client, db_session
    )

    create_response = await create_definition(
        client, user, organization, app
    )
    definition_id = create_response.json()["id"]

    archive_response = await client.post(
        f"{DEFINITION_URL}/{definition_id}/archive",
        params=request_params(organization, app),
        headers=auth_headers(user),
    )
    assert archive_response.status_code == 200

    response = await client.patch(
        f"{DEFINITION_URL}/{definition_id}",
        params=request_params(organization, app),
        headers=auth_headers(user),
        json={"name": "updated_name"},
    )

    assert response.status_code == 409


@pytest.mark.asyncio
async def test_archiving_twice_returns_conflict(
    client, db_session
):
    user, organization, app = await setup_context(
        client, db_session
    )

    create_response = await create_definition(
        client, user, organization, app
    )
    definition_id = create_response.json()["id"]

    url = f"{DEFINITION_URL}/{definition_id}/archive"
    params = request_params(organization, app)
    headers = auth_headers(user)

    first = await client.post(
        url, params=params, headers=headers
    )
    assert first.status_code == 200

    second = await client.post(
        url, params=params, headers=headers
    )
    assert second.status_code == 409
