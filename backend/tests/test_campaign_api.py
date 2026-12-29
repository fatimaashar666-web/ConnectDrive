from uuid import uuid4
import pytest
from app.core.security import hash_password, create_access_token
from app.models.user import User
from app.models.campaign_run import CampaignRun
from app.models.campaign_recipient import CampaignRecipient
from app.models.contact import Contact

TEST_PASSWORD = "StrongTestPassword123!"


def get_auth_headers(user):
    token = create_access_token(
        user.id,
        email_verified=True,
        token_version=0,
    )
    return {"Authorization": f"Bearer {token}"}


async def create_campaign_api_context(client, db_session):
    user = User(
        email=f"campaign-api-{uuid4().hex[:8]}@example.com",
        password_hash=hash_password(TEST_PASSWORD),
        full_name="Campaign API Test User",
        is_active=True,
        is_email_verified=True,
    )
    db_session.add(user)
    await db_session.flush()

    headers = get_auth_headers(user)

    organization_response = await client.post(
        "/api/v1/organizations",
        headers=headers,
        json={"name": f"Campaign API Org {uuid4().hex[:8]}"},
    )
    assert organization_response.status_code == 201

    organization = organization_response.json()

    app_response = await client.post(
        "/api/v1/apps",
        headers=headers,
        json={
            "organization_id": organization["id"],
            "name": "Campaign API App",
            "slug": f"campaign-api-{uuid4().hex[:8]}",
        },
    )
    assert app_response.status_code == 201

    return {
        "user": user,
        "headers": headers,
        "organization_id": organization["id"],
        "app_id": app_response.json()["id"],
    }


def campaign_payload(name=None):
    return {
        "name": name or f"Campaign {uuid4().hex[:8]}",
        "description": "Campaign API test",
        "channel": "email",
    }


@pytest.mark.asyncio
async def test_campaign_crud_endpoints(client, db_session):
    context = await create_campaign_api_context(client, db_session)

    params = {
        "organization_id": context["organization_id"],
        "app_id": context["app_id"],
    }
    headers = context["headers"]

    # Create
    create_response = await client.post(
        "/api/v1/campaigns",
        params=params,
        headers=headers,
        json=campaign_payload(),
    )

    assert create_response.status_code == 201

    created = create_response.json()
    campaign_id = created["id"]

    assert created["channel"] == "email"
    assert created["status"] == "draft"

    # List
    list_response = await client.get(
        "/api/v1/campaigns",
        params=params,
        headers=headers,
    )

    assert list_response.status_code == 200
    assert len(list_response.json()) == 1

    # Retrieve
    get_response = await client.get(
        f"/api/v1/campaigns/{campaign_id}",
        params=params,
        headers=headers,
    )

    assert get_response.status_code == 200
    assert get_response.json()["id"] == campaign_id

    # Update
    update_response = await client.patch(
        f"/api/v1/campaigns/{campaign_id}",
        params=params,
        headers=headers,
        json={
            "name": "Updated Campaign",
            "description": "Updated description",
            "status": "paused",
        },
    )

    assert update_response.status_code == 200

    updated = update_response.json()

    assert updated["name"] == "Updated Campaign"
    assert updated["status"] == "paused"

    # Delete
    delete_response = await client.delete(
        f"/api/v1/campaigns/{campaign_id}",
        params=params,
        headers=headers,
    )

    assert delete_response.status_code == 204

    # Verify deletion
    missing_response = await client.get(
        f"/api/v1/campaigns/{campaign_id}",
        params=params,
        headers=headers,
    )

    assert missing_response.status_code == 404


@pytest.mark.asyncio
async def test_campaign_endpoints_require_authentication(
    client,
    db_session,
):
    context = await create_campaign_api_context(client, db_session)

    params = {
        "organization_id": context["organization_id"],
        "app_id": context["app_id"],
    }

    create_response = await client.post(
        "/api/v1/campaigns",
        params=params,
        json=campaign_payload(),
    )

    list_response = await client.get(
        "/api/v1/campaigns",
        params=params,
    )

    get_response = await client.get(
        f"/api/v1/campaigns/{uuid4()}",
        params=params,
    )

    update_response = await client.patch(
        f"/api/v1/campaigns/{uuid4()}",
        params=params,
        json={"name": "Unauthorized"},
    )

    delete_response = await client.delete(
        f"/api/v1/campaigns/{uuid4()}",
        params=params,
    )

    assert create_response.status_code == 401
    assert list_response.status_code == 401
    assert get_response.status_code == 401
    assert update_response.status_code == 401
    assert delete_response.status_code == 401


@pytest.mark.asyncio
async def test_campaign_rejects_user_without_app_access(
    client,
    db_session,
):
    context = await create_campaign_api_context(client, db_session)

    outsider = User(
        email=f"outsider-{uuid4().hex[:8]}@example.com",
        password_hash=hash_password(TEST_PASSWORD),
        full_name="Campaign Outsider",
        is_active=True,
        is_email_verified=True,
    )
    db_session.add(outsider)
    await db_session.flush()

    response = await client.post(
        "/api/v1/campaigns",
        params={
            "organization_id": context["organization_id"],
            "app_id": context["app_id"],
        },
        headers=get_auth_headers(outsider),
        json=campaign_payload(),
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_campaign_returns_404_for_unknown_id(
    client,
    db_session,
):
    context = await create_campaign_api_context(client, db_session)

    response = await client.get(
        f"/api/v1/campaigns/{uuid4()}",
        params={
            "organization_id": context["organization_id"],
            "app_id": context["app_id"],
        },
        headers=context["headers"],
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_campaign_rejects_duplicate_name(
    client,
    db_session,
):
    context = await create_campaign_api_context(client, db_session)

    params = {
        "organization_id": context["organization_id"],
        "app_id": context["app_id"],
    }
    headers = context["headers"]
    name = f"Duplicate Campaign {uuid4().hex[:8]}"

    first_response = await client.post(
        "/api/v1/campaigns",
        params=params,
        headers=headers,
        json=campaign_payload(name),
    )
    assert first_response.status_code == 201

    second_response = await client.post(
        "/api/v1/campaigns",
        params=params,
        headers=headers,
        json=campaign_payload(name),
    )

    assert second_response.status_code == 409


@pytest.mark.asyncio
async def test_campaign_rejects_invalid_scheduled_date(
    client,
    db_session,
):
    context = await create_campaign_api_context(client, db_session)

    response = await client.post(
        "/api/v1/campaigns",
        params={
            "organization_id": context["organization_id"],
            "app_id": context["app_id"],
        },
        headers=context["headers"],
        json={
            **campaign_payload(),
            "scheduled_at": "2020-01-01T10:00:00+00:00",
        },
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_campaign_update_rejects_null_required_fields(
    client,
    db_session,
):
    context = await create_campaign_api_context(client, db_session)

    create_response = await client.post(
        "/api/v1/campaigns",
        params={
            "organization_id": context["organization_id"],
            "app_id": context["app_id"],
        },
        headers=context["headers"],
        json=campaign_payload(),
    )

    assert create_response.status_code == 201
    campaign_id = create_response.json()["id"]

    for payload in (
        {"name": None},
        {"status": None},
    ):
        response = await client.patch(
            f"/api/v1/campaigns/{campaign_id}",
            params={
                "organization_id": context["organization_id"],
                "app_id": context["app_id"],
            },
            headers=context["headers"],
            json=payload,
        )

        assert response.status_code == 422


@pytest.mark.asyncio
async def test_campaign_analytics_without_runs(client, db_session):
    context = await create_campaign_api_context(client, db_session)

    params = {
        "organization_id": context["organization_id"],
        "app_id": context["app_id"],
    }

    create_response = await client.post(
        "/api/v1/campaigns",
        params=params,
        headers=context["headers"],
        json=campaign_payload(),
    )

    assert create_response.status_code == 201
    campaign_id = create_response.json()["id"]

    response = await client.get(
        f"/api/v1/campaigns/{campaign_id}/analytics",
        params=params,
        headers=context["headers"],
    )

    assert response.status_code == 200

    data = response.json()

    assert data["campaign_id"] == campaign_id
    assert data["total_runs"] == 0
    assert data["total_recipients"] == 0
    assert data["processed_count"] == 0
    assert data["delivery_rate"] == 0
    assert data["failure_rate"] == 0
    assert data["runs"] == []


@pytest.mark.asyncio
async def test_campaign_analytics_aggregates_multiple_runs(
    client,
    db_session,
):
    context = await create_campaign_api_context(client, db_session)

    organization_id = context["organization_id"]
    app_id = context["app_id"]
    headers = context["headers"]

    params = {
        "organization_id": organization_id,
        "app_id": app_id,
    }

    create_response = await client.post(
        "/api/v1/campaigns",
        params=params,
        headers=headers,
        json=campaign_payload(),
    )

    assert create_response.status_code == 201

    campaign = create_response.json()
    campaign_id = campaign["id"]

    # Create two campaign runs.
    first_run = CampaignRun(
        organization_id=organization_id,
        app_id=app_id,
        campaign_id=campaign_id,
        status="completed",
    )

    second_run = CampaignRun(
        organization_id=organization_id,
        app_id=app_id,
        campaign_id=campaign_id,
        status="processing",
    )

    db_session.add_all([first_run, second_run])
    await db_session.flush()

    # Create seven contacts for the first run and two for the second.
    statuses_by_run = {
        first_run: [
            "pending",
            "queued",
            "sending",
            "sent",
            "delivered",
            "failed",
            "skipped",
        ],
        second_run: [
            "delivered",
            "failed",
        ],
    }

    for run, recipient_statuses in statuses_by_run.items():
        for index, recipient_status in enumerate(recipient_statuses):
            contact = Contact(
                organization_id=organization_id,
                app_id=app_id,
                external_id=f"analytics-{run.id}-{index}",
                first_name="Analytics",
                last_name="Test",
            )

            db_session.add(contact)
            await db_session.flush()

            recipient = CampaignRecipient(
                organization_id=organization_id,
                app_id=app_id,
                campaign_run_id=run.id,
                contact_id=contact.id,
                recipient_address=f"analytics-{run.id}-{index}@example.com",
                status=recipient_status,
            )

            db_session.add(recipient)

    await db_session.flush()

    response = await client.get(
        f"/api/v1/campaigns/{campaign_id}/analytics",
        params=params,
        headers=headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["campaign_id"] == campaign_id
    assert data["campaign_name"] == campaign["name"]
    assert data["total_runs"] == 2

    assert data["total_recipients"] == 9
    assert data["processed_count"] == 6

    assert data["pending_count"] == 1
    assert data["queued_count"] == 1
    assert data["sending_count"] == 1
    assert data["sent_count"] == 1
    assert data["delivered_count"] == 2
    assert data["failed_count"] == 2
    assert data["skipped_count"] == 1

    assert data["delivery_rate"] == 22.22
    assert data["failure_rate"] == 22.22

    assert len(data["runs"]) == 2

    run_results = {
        item["campaign_run_id"]: item
        for item in data["runs"]
    }

    first = run_results[str(first_run.id)]
    second = run_results[str(second_run.id)]

    assert first["total_recipients"] == 7
    assert first["pending_count"] == 1
    assert first["queued_count"] == 1
    assert first["sending_count"] == 1
    assert first["sent_count"] == 1
    assert first["delivered_count"] == 1
    assert first["failed_count"] == 1
    assert first["skipped_count"] == 1

    assert second["total_recipients"] == 2
    assert second["delivered_count"] == 1
    assert second["failed_count"] == 1


@pytest.mark.asyncio
async def test_campaign_analytics_returns_404_for_unknown_campaign(
    client,
    db_session,
):
    context = await create_campaign_api_context(client, db_session)

    response = await client.get(
        f"/api/v1/campaigns/{uuid4()}/analytics",
        params={
            "organization_id": context["organization_id"],
            "app_id": context["app_id"],
        },
        headers=context["headers"],
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_campaign_analytics_requires_authentication(
    client,
    db_session,
):
    context = await create_campaign_api_context(client, db_session)

    params = {
        "organization_id": context["organization_id"],
        "app_id": context["app_id"],
    }

    create_response = await client.post(
        "/api/v1/campaigns",
        params=params,
        headers=context["headers"],
        json=campaign_payload(),
    )

    assert create_response.status_code == 201
    campaign_id = create_response.json()["id"]

    response = await client.get(
        f"/api/v1/campaigns/{campaign_id}/analytics",
        params=params,
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_campaign_analytics_rejects_user_without_app_access(
    client,
    db_session,
):
    context = await create_campaign_api_context(client, db_session)

    params = {
        "organization_id": context["organization_id"],
        "app_id": context["app_id"],
    }

    create_response = await client.post(
        "/api/v1/campaigns",
        params=params,
        headers=context["headers"],
        json=campaign_payload(),
    )

    assert create_response.status_code == 201
    campaign_id = create_response.json()["id"]

    outsider = User(
        email=f"analytics-outsider-{uuid4().hex[:8]}@example.com",
        password_hash=hash_password(TEST_PASSWORD),
        full_name="Analytics Outsider",
        is_active=True,
        is_email_verified=True,
    )

    db_session.add(outsider)
    await db_session.flush()

    response = await client.get(
        f"/api/v1/campaigns/{campaign_id}/analytics",
        params=params,
        headers=get_auth_headers(outsider),
    )

    assert response.status_code == 403

