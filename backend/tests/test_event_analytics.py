
from datetime import datetime, timezone, timedelta
from uuid import uuid4

import pytest

from app.core.security import hash_password, create_access_token
from app.models.user import User
from app.models.event import Event


EVENT_URL = "/api/v1/events"
ANALYTICS_URL = f"{EVENT_URL}/analytics"

TEST_PASSWORD = "StrongTestPassword123!"


async def create_user(
    db_session,
    email="event-analytics-test@example.com",
):
    user = User(
        email=email,
        password_hash=hash_password(TEST_PASSWORD),
        full_name="Event Analytics Test User",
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
        "/api/v1/organizations",
        headers=auth_headers(user),
        json={"name": "Event Analytics Organization"},
    )
    assert organization_response.status_code == 201
    organization = organization_response.json()

    app_response = await client.post(
        "/api/v1/apps",
        headers=auth_headers(user),
        json={
            "organization_id": organization["id"],
            "name": "Event Analytics App",
            "slug": "event-analytics-app",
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


async def create_event(
    client,
    user,
    organization,
    app,
    name="product_viewed",
    occurred_at=None,
    source="api",
    contact_id=None,
):
    payload = {
        "name": name,
        "properties": {"test": True},
        "source": source,
        "occurred_at": (
            occurred_at or datetime.now(timezone.utc)
        ).isoformat(),
    }

    if contact_id is not None:
        payload["contact_id"] = str(contact_id)

    return await client.post(
        EVENT_URL,
        params=request_params(organization, app),
        headers=auth_headers(user),
        json=payload,
    )


@pytest.mark.asyncio
async def test_empty_event_analytics(client, db_session):
    user, organization, app = await setup_context(
        client, db_session
    )

    response = await client.get(
        ANALYTICS_URL,
        params=request_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    data = response.json()

    assert data["total_events"] == 0
    assert data["unique_event_names"] == 0
    assert data["unique_contacts"] == 0
    assert data["event_counts"] == []
    assert data["daily_counts"] == []
    assert data["source_counts"] == []


@pytest.mark.asyncio
async def test_event_analytics_aggregates_names_and_sources(
    client, db_session
):
    user, organization, app = await setup_context(
        client, db_session
    )

    now = datetime.now(timezone.utc)

    events = [
        ("product_viewed", "api"),
        ("product_viewed", "sdk"),
        ("purchase_completed", "api"),
        ("cart_abandoned", "import"),
    ]

    for name, source in events:
        response = await create_event(
            client,
            user,
            organization,
            app,
            name=name,
            source=source,
            occurred_at=now,
        )
        assert response.status_code == 201

    response = await client.get(
        ANALYTICS_URL,
        params=request_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    data = response.json()

    assert data["total_events"] == 4
    assert data["unique_event_names"] == 3
    assert data["unique_contacts"] == 0

    assert {
        item["name"]: item["count"]
        for item in data["event_counts"]
    } == {
        "product_viewed": 2,
        "purchase_completed": 1,
        "cart_abandoned": 1,
    }

    assert {
        item["source"]: item["count"]
        for item in data["source_counts"]
    } == {
        "api": 2,
        "sdk": 1,
        "import": 1,
    }


@pytest.mark.asyncio
async def test_event_analytics_groups_events_by_day(
    client, db_session
):
    user, organization, app = await setup_context(
        client, db_session
    )

    first_day = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
    second_day = datetime(2026, 12, 2, 10, 0, tzinfo=timezone.utc)

    for occurred_at in (
        first_day,
        first_day + timedelta(hours=2),
        second_day,
    ):
        response = await create_event(
            client,
            user,
            organization,
            app,
            occurred_at=occurred_at,
        )
        assert response.status_code == 201

    response = await client.get(
        ANALYTICS_URL,
        params=request_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    daily_counts = response.json()["daily_counts"]

    assert len(daily_counts) == 2
    assert [item["count"] for item in daily_counts] == [2, 1]


@pytest.mark.asyncio
async def test_event_analytics_filters_by_date_range(
    client, db_session
):
    user, organization, app = await setup_context(
        client, db_session
    )

    dates = [
        datetime(2026, 12, 1, tzinfo=timezone.utc),
        datetime(2026, 12, 2, tzinfo=timezone.utc),
        datetime(2026, 12, 3, tzinfo=timezone.utc),
    ]

    for occurred_at in dates:
        response = await create_event(
            client,
            user,
            organization,
            app,
            occurred_at=occurred_at,
        )
        assert response.status_code == 201

    response = await client.get(
        ANALYTICS_URL,
        params={
            **request_params(organization, app),
            "occurred_after": dates[1].isoformat(),
            "occurred_before": dates[2].isoformat(),
        },
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["total_events"] == 2


@pytest.mark.asyncio
async def test_event_analytics_rejects_invalid_date_range(
    client, db_session
):
    user, organization, app = await setup_context(
        client, db_session
    )

    response = await client.get(
        ANALYTICS_URL,
        params={
            **request_params(organization, app),
            "occurred_after": "2026-12-03T00:00:00+00:00",
            "occurred_before": "2026-12-01T00:00:00+00:00",
        },
        headers=auth_headers(user),
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_event_analytics_rejects_timezone_naive_dates(
    client, db_session
):
    user, organization, app = await setup_context(
        client, db_session
    )

    response = await client.get(
        ANALYTICS_URL,
        params={
            **request_params(organization, app),
            "occurred_after": "2026-12-01T00:00:00",
        },
        headers=auth_headers(user),
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_event_analytics_requires_authentication(
    client, db_session
):
    _, organization, app = await setup_context(
        client, db_session
    )

    response = await client.get(
        ANALYTICS_URL,
        params=request_params(organization, app),
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_another_user_cannot_access_event_analytics(
    client, db_session
):
    _, organization, app = await setup_context(
        client, db_session
    )

    another_user = await create_user(
        db_session,
        email="another-event-analytics@example.com",
    )

    response = await client.get(
        ANALYTICS_URL,
        params=request_params(organization, app),
        headers=auth_headers(another_user),
    )

    assert response.status_code == 403
