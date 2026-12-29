
from uuid import uuid4

import pytest

from app.core.security import hash_password, create_access_token
from app.models.user import User


TEST_PASSWORD = "StrongTestPassword123!"


def get_auth_headers(user):
    token = create_access_token(
        user.id,
        email_verified=True,
        token_version=0,
    )
    return {"Authorization": f"Bearer {token}"}


async def create_template_context(client, db_session):
    user = User(
        email=f"template-{uuid4().hex[:8]}@example.com",
        password_hash=hash_password(TEST_PASSWORD),
        full_name="Template Test User",
        is_active=True,
        is_email_verified=True,
    )
    db_session.add(user)
    await db_session.flush()

    headers = get_auth_headers(user)

    organization_response = await client.post(
        "/api/v1/organizations",
        headers=headers,
        json={"name": f"Template Org {uuid4().hex[:8]}"},
    )
    assert organization_response.status_code == 201
    organization = organization_response.json()

    app_response = await client.post(
        "/api/v1/apps",
        headers=headers,
        json={
            "organization_id": organization["id"],
            "name": "Template Test App",
            "slug": f"template-{uuid4().hex[:8]}",
        },
    )
    assert app_response.status_code == 201
    app = app_response.json()

    return {
        "user": user,
        "headers": headers,
        "organization_id": organization["id"],
        "app_id": app["id"],
    }


def template_payload(name=None):
    return {
        "name": name or f"Welcome Template {uuid4().hex[:8]}",
        "description": "Template API test",
        "channel": "email",
        "subject": "Welcome!",
        "content": {"body": "Hello {{ first_name }}"},
    }


@pytest.mark.asyncio
async def test_template_crud_endpoints(client, db_session):
    context = await create_template_context(client, db_session)

    params = {
        "organization_id": context["organization_id"],
        "app_id": context["app_id"],
    }
    headers = context["headers"]

    # Create
    create_response = await client.post(
        "/api/v1/templates",
        params=params,
        headers=headers,
        json=template_payload(),
    )

    assert create_response.status_code == 201
    created = create_response.json()
    template_id = created["id"]

    assert created["name"].startswith("Welcome Template")
    assert created["channel"] == "email"
    assert created["status"] == "draft"

    # List
    list_response = await client.get(
        "/api/v1/templates",
        params=params,
        headers=headers,
    )

    assert list_response.status_code == 200
    assert len(list_response.json()) == 1
    assert list_response.json()[0]["id"] == template_id

    # Retrieve
    get_response = await client.get(
        f"/api/v1/templates/{template_id}",
        params=params,
        headers=headers,
    )

    assert get_response.status_code == 200
    assert get_response.json()["id"] == template_id

    # Update
    update_response = await client.patch(
        f"/api/v1/templates/{template_id}",
        params=params,
        headers=headers,
        json={
            "name": "Updated Welcome Template",
            "subject": "Updated subject",
            "status": "active",
        },
    )

    assert update_response.status_code == 200
    updated = update_response.json()

    assert updated["name"] == "Updated Welcome Template"
    assert updated["subject"] == "Updated subject"
    assert updated["status"] == "active"

    # Delete
    delete_response = await client.delete(
        f"/api/v1/templates/{template_id}",
        params=params,
        headers=headers,
    )

    assert delete_response.status_code == 204

    # Verify deletion
    missing_response = await client.get(
        f"/api/v1/templates/{template_id}",
        params=params,
        headers=headers,
    )

    assert missing_response.status_code == 404


@pytest.mark.asyncio
async def test_template_endpoints_require_authentication(
    client,
    db_session,
):
    context = await create_template_context(client, db_session)

    params = {
        "organization_id": context["organization_id"],
        "app_id": context["app_id"],
    }

    create_response = await client.post(
        "/api/v1/templates",
        params=params,
        json=template_payload(),
    )
    list_response = await client.get(
        "/api/v1/templates",
        params=params,
    )
    get_response = await client.get(
        f"/api/v1/templates/{uuid4()}",
        params=params,
    )
    update_response = await client.patch(
        f"/api/v1/templates/{uuid4()}",
        params=params,
        json={"name": "Unauthorized update"},
    )
    delete_response = await client.delete(
        f"/api/v1/templates/{uuid4()}",
        params=params,
    )

    assert create_response.status_code == 401
    assert list_response.status_code == 401
    assert get_response.status_code == 401
    assert update_response.status_code == 401
    assert delete_response.status_code == 401


@pytest.mark.asyncio
async def test_template_rejects_user_without_app_access(
    client,
    db_session,
):
    context = await create_template_context(client, db_session)

    another_user = User(
        email=f"outsider-{uuid4().hex[:8]}@example.com",
        password_hash=hash_password(TEST_PASSWORD),
        full_name="Unauthorized User",
        is_active=True,
        is_email_verified=True,
    )
    db_session.add(another_user)
    await db_session.flush()

    outsider_headers = get_auth_headers(another_user)

    response = await client.post(
        "/api/v1/templates",
        params={
            "organization_id": context["organization_id"],
            "app_id": context["app_id"],
        },
        headers=outsider_headers,
        json=template_payload(),
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_template_returns_404_for_unknown_id(
    client,
    db_session,
):
    context = await create_template_context(client, db_session)

    response = await client.get(
        f"/api/v1/templates/{uuid4()}",
        params={
            "organization_id": context["organization_id"],
            "app_id": context["app_id"],
        },
        headers=context["headers"],
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_template_rejects_duplicate_name(
    client,
    db_session,
):
    context = await create_template_context(client, db_session)

    params = {
        "organization_id": context["organization_id"],
        "app_id": context["app_id"],
    }
    headers = context["headers"]
    name = f"Duplicate Template {uuid4().hex[:8]}"

    first_response = await client.post(
        "/api/v1/templates",
        params=params,
        headers=headers,
        json=template_payload(name),
    )
    assert first_response.status_code == 201

    second_response = await client.post(
        "/api/v1/templates",
        params=params,
        headers=headers,
        json=template_payload(name),
    )

    assert second_response.status_code == 409


@pytest.mark.asyncio
async def test_template_update_rejects_null_required_fields(
    client,
    db_session,
):
    context = await create_template_context(client, db_session)

    create_response = await client.post(
        "/api/v1/templates",
        params={
            "organization_id": context["organization_id"],
            "app_id": context["app_id"],
        },
        headers=context["headers"],
        json=template_payload(),
    )
    assert create_response.status_code == 201

    template_id = create_response.json()["id"]

    for payload in (
        {"name": None},
        {"content": None},
        {"status": None},
    ):
        response = await client.patch(
            f"/api/v1/templates/{template_id}",
            params={
                "organization_id": context["organization_id"],
                "app_id": context["app_id"],
            },
            headers=context["headers"],
            json=payload,
        )

        assert response.status_code == 422
