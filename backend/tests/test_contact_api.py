
import pytest
from uuid import uuid4
import csv
import io

from app.core.security import hash_password, create_access_token
from app.models.user import User


BASE_URL = "/api/v1/contacts"
ORGANIZATION_URL = "/api/v1/organizations"
APP_URL = "/api/v1/apps"

TEST_PASSWORD = "StrongTestPassword123!"


async def create_user(
    db_session,
    email="contact-test@example.com",
):
    user = User(
        email=email,
        password_hash=hash_password(TEST_PASSWORD),
        full_name="Contact Test User",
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


async def create_organization(client, user):
    response = await client.post(
        ORGANIZATION_URL,
        headers=auth_headers(user),
        json={"name": "Contact Test Organization"},
    )

    assert response.status_code == 201
    return response.json()


async def create_app(client, user, organization_id):
    response = await client.post(
        APP_URL,
        headers=auth_headers(user),
        json={
            "organization_id": organization_id,
            "name": "Contact Test App",
            "slug": "contact-test-app",
        },
    )

    assert response.status_code == 201
    return response.json()


async def setup_contact_context(client, db_session):
    user = await create_user(db_session)
    organization = await create_organization(client, user)
    app = await create_app(client, user, organization["id"])

    return user, organization, app


def contact_params(organization, app):
    return {
        "organization_id": organization["id"],
        "app_id": app["id"],
    }


async def create_contact(
    client,
    user,
    organization,
    app,
    external_id="contact-001",
    first_name="Ali",
    last_name="Khan",
):
    return await client.post(
        BASE_URL,
        params=contact_params(organization, app),
        headers=auth_headers(user),
        json={
            "external_id": external_id,
            "first_name": first_name,
            "last_name": last_name,
            "custom_attributes": {"city": "Karachi"},
        },
    )


# --------------------------------------------------
# CREATE CONTACT
# --------------------------------------------------

@pytest.mark.asyncio
async def test_create_contact(client, db_session):
    user, organization, app = await setup_contact_context(
        client, db_session
    )

    response = await create_contact(
        client, user, organization, app
    )

    assert response.status_code == 201

    body = response.json()

    assert body["first_name"] == "Ali"
    assert body["last_name"] == "Khan"
    assert body["full_name"] == "Ali Khan"
    assert body["external_id"] == "contact-001"
    assert body["custom_attributes"]["city"] == "Karachi"
    assert body["status"] == "active"
    assert body["organization_id"] == organization["id"]
    assert body["app_id"] == app["id"]


@pytest.mark.asyncio
async def test_create_contact_without_external_id(
    client, db_session
):
    user, organization, app = await setup_contact_context(
        client, db_session
    )

    response = await client.post(
        BASE_URL,
        params=contact_params(organization, app),
        headers=auth_headers(user),
        json={"first_name": "Sara", "last_name": "Ahmed"},
    )

    assert response.status_code == 201
    assert response.json()["external_id"] is None
    assert response.json()["full_name"] == "Sara Ahmed"


@pytest.mark.asyncio
async def test_create_contact_duplicate_external_id(
    client, db_session
):
    user, organization, app = await setup_contact_context(
        client, db_session
    )

    first = await create_contact(
        client, user, organization, app
    )
    assert first.status_code == 201

    second = await create_contact(
        client,
        user,
        organization,
        app,
        external_id="contact-001",
    )

    assert second.status_code == 409


# --------------------------------------------------
# LIST AND SEARCH CONTACTS
# --------------------------------------------------

@pytest.mark.asyncio
async def test_list_contacts(client, db_session):
    user, organization, app = await setup_contact_context(
        client, db_session
    )

    await create_contact(
        client, user, organization, app, "contact-001"
    )
    await create_contact(
        client, user, organization, app, "contact-002",
        "Sara", "Ahmed",
    )

    response = await client.get(
        BASE_URL,
        params=contact_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


@pytest.mark.asyncio
async def test_search_contacts(client, db_session):
    user, organization, app = await setup_contact_context(
        client, db_session
    )

    await create_contact(
        client, user, organization, app, "contact-001",
        "Ali", "Khan",
    )
    await create_contact(
        client, user, organization, app, "contact-002",
        "Sara", "Ahmed",
    )

    response = await client.get(
        BASE_URL,
        params={
            **contact_params(organization, app),
            "search": "Sara",
        },
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["first_name"] == "Sara"


@pytest.mark.asyncio
async def test_list_contacts_pagination(client, db_session):
    user, organization, app = await setup_contact_context(
        client, db_session
    )

    for index in range(3):
        response = await create_contact(
            client,
            user,
            organization,
            app,
            external_id=f"contact-{index}",
        )
        assert response.status_code == 201

    response = await client.get(
        BASE_URL,
        params={
            **contact_params(organization, app),
            "limit": 2,
            "offset": 0,
        },
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


# --------------------------------------------------
# GET CONTACT
# --------------------------------------------------

@pytest.mark.asyncio
async def test_get_contact(client, db_session):
    user, organization, app = await setup_contact_context(
        client, db_session
    )

    created = await create_contact(
        client, user, organization, app
    )
    contact_id = created.json()["id"]

    response = await client.get(
        f"{BASE_URL}/{contact_id}",
        params=contact_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["id"] == contact_id


@pytest.mark.asyncio
async def test_get_contact_not_found(client, db_session):
    user, organization, app = await setup_contact_context(
        client, db_session
    )

    response = await client.get(
        f"{BASE_URL}/{uuid4()}",
        params=contact_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 404


# --------------------------------------------------
# UPDATE CONTACT
# --------------------------------------------------

@pytest.mark.asyncio
async def test_update_contact(client, db_session):
    user, organization, app = await setup_contact_context(
        client, db_session
    )

    created = await create_contact(
        client, user, organization, app
    )
    contact_id = created.json()["id"]

    response = await client.patch(
        f"{BASE_URL}/{contact_id}",
        params=contact_params(organization, app),
        headers=auth_headers(user),
        json={
            "first_name": "Muhammad",
            "custom_attributes": {"city": "Lahore"},
        },
    )

    assert response.status_code == 200

    body = response.json()
    assert body["first_name"] == "Muhammad"
    assert body["full_name"] == "Muhammad Khan"
    assert body["custom_attributes"]["city"] == "Lahore"


# --------------------------------------------------
# ARCHIVE CONTACT
# --------------------------------------------------

@pytest.mark.asyncio
async def test_archive_contact(client, db_session):
    user, organization, app = await setup_contact_context(
        client, db_session
    )

    created = await create_contact(
        client, user, organization, app
    )
    contact_id = created.json()["id"]

    response = await client.post(
        f"{BASE_URL}/{contact_id}/archive",
        params=contact_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "archived"

    active_contacts = await client.get(
        BASE_URL,
        params=contact_params(organization, app),
        headers=auth_headers(user),
    )

    assert active_contacts.status_code == 200
    assert len(active_contacts.json()) == 0

    archived_contacts = await client.get(
        BASE_URL,
        params={
            **contact_params(organization, app),
            "status": "archived",
        },
        headers=auth_headers(user),
    )

    assert archived_contacts.status_code == 200
    assert len(archived_contacts.json()) == 1


@pytest.mark.asyncio
async def test_archive_contact_twice(client, db_session):
    user, organization, app = await setup_contact_context(
        client, db_session
    )

    created = await create_contact(
        client, user, organization, app
    )
    contact_id = created.json()["id"]

    first = await client.post(
        f"{BASE_URL}/{contact_id}/archive",
        params=contact_params(organization, app),
        headers=auth_headers(user),
    )
    assert first.status_code == 200

    second = await client.post(
        f"{BASE_URL}/{contact_id}/archive",
        params=contact_params(organization, app),
        headers=auth_headers(user),
    )

    assert second.status_code == 409


# --------------------------------------------------
# AUTHENTICATION AND TENANT SECURITY
# --------------------------------------------------

@pytest.mark.asyncio
async def test_list_contacts_without_token(client):
    response = await client.get(
        BASE_URL,
        params={
            "organization_id": str(uuid4()),
            "app_id": str(uuid4()),
        },
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_contact_access_from_another_organization(
    client, db_session
):
    owner, organization, app = await setup_contact_context(
        client, db_session
    )

    created = await create_contact(
        client, owner, organization, app
    )
    contact_id = created.json()["id"]

    another_user = await create_user(
        db_session,
        email="another-contact-user@example.com",
    )

    response = await client.get(
        f"{BASE_URL}/{contact_id}",
        params=contact_params(organization, app),
        headers=auth_headers(another_user),
    )

    assert response.status_code == 403

# --------------------------------------------------
# CSV IMPORT
# --------------------------------------------------

@pytest.mark.asyncio
async def test_import_contacts_csv_with_duplicates(client, db_session):
    user, organization, app = await setup_contact_context(
        client, db_session
    )

    # Create a contact that already exists.
    existing = await create_contact(
        client, user, organization, app,
        external_id="contact-001",
    )
    assert existing.status_code == 201

    csv_content = (
        "external_id,first_name,last_name,custom_attributes\n"
        'contact-002,Sara,Ahmed,"{""city"": ""Lahore""}"\n'
        "contact-001,Ali,Khan,{}\n"
        "contact-003,Omar,Malik,{}\n"
    )

    response = await client.post(
        f"{BASE_URL}/import",
        params=contact_params(organization, app),
        headers=auth_headers(user),
        files={
            "file": (
                "contacts.csv",
                csv_content.encode("utf-8"),
                "text/csv",
            )
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["total_rows"] == 3
    assert body["imported"] == 2
    assert body["skipped_duplicates"] == 1
    assert body["failed"] == 0
    assert body["errors"][0]["row"] == 3


@pytest.mark.asyncio
async def test_import_contacts_csv_reports_invalid_rows(
    client, db_session
):
    user, organization, app = await setup_contact_context(
        client, db_session
    )

    csv_content = (
        "external_id,first_name,custom_attributes\n"
        'contact-001,Ali,"not-json"\n'
        'contact-002,Sara,"[]"\n'
    )

    response = await client.post(
        f"{BASE_URL}/import",
        params=contact_params(organization, app),
        headers=auth_headers(user),
        files={
            "file": (
                "contacts.csv",
                csv_content.encode("utf-8"),
                "text/csv",
            )
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["total_rows"] == 2
    assert body["imported"] == 0
    assert body["skipped_duplicates"] == 0
    assert body["failed"] == 2
    assert len(body["errors"]) == 2


@pytest.mark.asyncio
async def test_import_contacts_requires_authentication(client):
    response = await client.post(
        f"{BASE_URL}/import",
        params={
            "organization_id": str(uuid4()),
            "app_id": str(uuid4()),
        },
        files={
            "file": (
                "contacts.csv",
                b"external_id,first_name\ncontact-001,Ali\n",
                "text/csv",
            )
        },
    )

    assert response.status_code == 401


# --------------------------------------------------
# CSV EXPORT
# --------------------------------------------------

@pytest.mark.asyncio
async def test_export_contacts_csv(client, db_session):
    user, organization, app = await setup_contact_context(
        client, db_session
    )

    created = await create_contact(
        client,
        user,
        organization,
        app,
        external_id="contact-001",
        first_name="Ali",
        last_name="Khan",
    )
    assert created.status_code == 201

    response = await client.get(
        f"{BASE_URL}/export",
        params=contact_params(organization, app),
        headers=auth_headers(user),
    )

    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert "connectdrive_contacts.csv" in response.headers[
        "content-disposition"
    ]

    
    reader = csv.DictReader(
        io.StringIO(response.text.lstrip("\ufeff"))
    )
    rows = list(reader)

    assert len(rows) == 1
    assert rows[0]["external_id"] == "contact-001"
    assert rows[0]["first_name"] == "Ali"
    assert rows[0]["last_name"] == "Khan"
    assert rows[0]["full_name"] == "Ali Khan"


@pytest.mark.asyncio
async def test_export_contacts_requires_authentication(client):
    response = await client.get(
        f"{BASE_URL}/export",
        params={
            "organization_id": str(uuid4()),
            "app_id": str(uuid4()),
        },
    )

    assert response.status_code == 401