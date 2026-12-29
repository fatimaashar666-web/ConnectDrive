
from datetime import datetime, timezone

import pytest

from app.core.security import create_access_token, hash_password
from app.models.user import User
from app.models.organization_member import OrganizationMember


TEST_PASSWORD = "StrongTestPassword123!"


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

async def create_user(
    db_session,
    email="test@example.com",
    full_name="Test User",
):
    user = User(
        email=email,
        password_hash=hash_password(TEST_PASSWORD),
        full_name=full_name,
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


async def create_organization(client, owner):
    response = await client.post(
        "/api/v1/organizations",
        json={
            "name": "Test Organization",
        },
        headers=auth_headers(owner),
    )

    assert response.status_code == 201

    return response.json()["id"]


async def add_member(
    db_session,
    organization_id,
    user,
    role="member",
):
    membership = OrganizationMember(
        organization_id=organization_id,
        user_id=user.id,
        role=role,
        status="active",
        joined_at=datetime.now(timezone.utc),
    )

    db_session.add(membership)
    await db_session.flush()

    return membership


async def create_invitation(
    client,
    organization_id,
    owner,
    email="invitee@example.com",
    role="member",
):
    return await client.post(
        f"/api/v1/organizations/{organization_id}/invites",
        json={
            "email": email,
            "role": role,
        },
        headers=auth_headers(owner),
    )


# --------------------------------------------------
# LIST ORGANIZATION MEMBERS
# --------------------------------------------------

@pytest.mark.asyncio
async def test_owner_can_list_organization_members(
    client,
    db_session,
):
    owner = await create_user(
        db_session,
        "owner@example.com",
        "Organization Owner",
    )

    member = await create_user(
        db_session,
        "member@example.com",
        "Organization Member",
    )

    organization_id = await create_organization(client, owner)

    await add_member(
        db_session,
        organization_id,
        member,
    )

    response = await client.get(
        f"/api/v1/organizations/{organization_id}/members",
        headers=auth_headers(owner),
    )

    assert response.status_code == 200

    members = response.json()

    assert len(members) == 2

    emails = [item["email"] for item in members]

    assert "owner@example.com" in emails
    assert "member@example.com" in emails


@pytest.mark.asyncio
async def test_non_member_cannot_list_organization_members(
    client,
    db_session,
):
    owner = await create_user(
        db_session,
        "owner@example.com",
    )

    outsider = await create_user(
        db_session,
        "outsider@example.com",
    )

    organization_id = await create_organization(client, owner)

    response = await client.get(
        f"/api/v1/organizations/{organization_id}/members",
        headers=auth_headers(outsider),
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_list_members_requires_authentication(
    client,
    db_session,
):
    owner = await create_user(
        db_session,
        "owner@example.com",
    )

    organization_id = await create_organization(client, owner)

    response = await client.get(
        f"/api/v1/organizations/{organization_id}/members",
    )

    assert response.status_code == 401


# --------------------------------------------------
# CREATE ORGANIZATION INVITATIONS
# --------------------------------------------------

@pytest.mark.asyncio
async def test_owner_can_invite_member(
    client,
    db_session,
):
    owner = await create_user(
        db_session,
        "owner@example.com",
    )

    organization_id = await create_organization(client, owner)

    response = await create_invitation(
        client,
        organization_id,
        owner,
        email="  NEWUSER@EXAMPLE.COM  ",
    )

    assert response.status_code == 201

    data = response.json()

    assert data["email"] == "newuser@example.com"
    assert data["role"] == "member"
    assert data["status"] == "pending"
    assert data["invitation_token"]


@pytest.mark.asyncio
async def test_owner_can_invite_admin(
    client,
    db_session,
):
    owner = await create_user(
        db_session,
        "owner@example.com",
    )

    organization_id = await create_organization(client, owner)

    response = await create_invitation(
        client,
        organization_id,
        owner,
        email="admin@example.com",
        role="admin",
    )

    assert response.status_code == 201
    assert response.json()["role"] == "admin"


@pytest.mark.asyncio
async def test_duplicate_pending_invitation_returns_conflict(
    client,
    db_session,
):
    owner = await create_user(
        db_session,
        "owner@example.com",
    )

    organization_id = await create_organization(client, owner)

    first_response = await create_invitation(
        client,
        organization_id,
        owner,
        email="invitee@example.com",
    )

    assert first_response.status_code == 201

    second_response = await create_invitation(
        client,
        organization_id,
        owner,
        email="invitee@example.com",
    )

    assert second_response.status_code == 409


@pytest.mark.asyncio
async def test_member_cannot_create_invitation(
    client,
    db_session,
):
    owner = await create_user(
        db_session,
        "owner@example.com",
    )

    member = await create_user(
        db_session,
        "member@example.com",
    )

    organization_id = await create_organization(client, owner)

    await add_member(
        db_session,
        organization_id,
        member,
    )

    response = await create_invitation(
        client,
        organization_id,
        member,
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_admin_cannot_invite_another_admin(
    client,
    db_session,
):
    owner = await create_user(
        db_session,
        "owner@example.com",
    )

    admin = await create_user(
        db_session,
        "admin@example.com",
    )

    organization_id = await create_organization(client, owner)

    await add_member(
        db_session,
        organization_id,
        admin,
        role="admin",
    )

    response = await create_invitation(
        client,
        organization_id,
        admin,
        email="another-admin@example.com",
        role="admin",
    )

    assert response.status_code == 403


# --------------------------------------------------
# LIST AND REVOKE INVITATIONS
# --------------------------------------------------

@pytest.mark.asyncio
async def test_owner_can_list_organization_invitations(
    client,
    db_session,
):
    owner = await create_user(
        db_session,
        "owner@example.com",
    )

    organization_id = await create_organization(client, owner)

    await create_invitation(
        client,
        organization_id,
        owner,
        email="invitee@example.com",
    )

    response = await client.get(
        f"/api/v1/organizations/{organization_id}/invites",
        headers=auth_headers(owner),
    )

    assert response.status_code == 200

    invitations = response.json()

    assert len(invitations) == 1
    assert invitations[0]["email"] == "invitee@example.com"
    assert invitations[0]["status"] == "pending"


@pytest.mark.asyncio
async def test_owner_can_revoke_invitation(
    client,
    db_session,
):
    owner = await create_user(
        db_session,
        "owner@example.com",
    )

    organization_id = await create_organization(client, owner)

    invite_response = await create_invitation(
        client,
        organization_id,
        owner,
        email="invitee@example.com",
    )

    invitation_id = invite_response.json()["id"]

    response = await client.post(
        f"/api/v1/organizations/{organization_id}/invites/{invitation_id}/revoke",
        headers=auth_headers(owner),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "revoked"


# --------------------------------------------------
# ACCEPT ORGANIZATION INVITATIONS
# --------------------------------------------------

@pytest.mark.asyncio
async def test_user_can_accept_invitation(
    client,
    db_session,
):
    owner = await create_user(
        db_session,
        "owner@example.com",
    )

    invitee = await create_user(
        db_session,
        "invitee@example.com",
    )

    organization_id = await create_organization(client, owner)

    invite_response = await create_invitation(
        client,
        organization_id,
        owner,
        email="invitee@example.com",
    )

    assert invite_response.status_code == 201

    invitation_token = invite_response.json()["invitation_token"]

    response = await client.post(
        "/api/v1/organizations/invitations/accept",
        json={
            "token": invitation_token,
        },
        headers=auth_headers(invitee),
    )

    assert response.status_code == 200

    assert response.json()["message"] == (
        "Organization invitation accepted successfully."
    )

    members_response = await client.get(
        f"/api/v1/organizations/{organization_id}/members",
        headers=auth_headers(owner),
    )

    assert members_response.status_code == 200

    emails = [
        member["email"]
        for member in members_response.json()
    ]

    assert "invitee@example.com" in emails


@pytest.mark.asyncio
async def test_different_email_cannot_accept_invitation(
    client,
    db_session,
):
    owner = await create_user(
        db_session,
        "owner@example.com",
    )

    wrong_user = await create_user(
        db_session,
        "wrong@example.com",
    )

    organization_id = await create_organization(client, owner)

    invite_response = await create_invitation(
        client,
        organization_id,
        owner,
        email="invitee@example.com",
    )

    invitation_token = invite_response.json()["invitation_token"]

    response = await client.post(
        "/api/v1/organizations/invitations/accept",
        json={
            "token": invitation_token,
        },
        headers=auth_headers(wrong_user),
    )

    assert response.status_code == 400


# --------------------------------------------------
# UPDATE MEMBER ROLE
# --------------------------------------------------

@pytest.mark.asyncio
async def test_owner_can_update_member_role(
    client,
    db_session,
):
    owner = await create_user(
        db_session,
        "owner@example.com",
    )

    member = await create_user(
        db_session,
        "member@example.com",
    )

    organization_id = await create_organization(client, owner)

    membership = await add_member(
        db_session,
        organization_id,
        member,
    )

    response = await client.patch(
        f"/api/v1/organizations/{organization_id}/members/{membership.id}/role",
        json={
            "role": "admin",
        },
        headers=auth_headers(owner),
    )

    assert response.status_code == 200

    assert response.json()["message"]


@pytest.mark.asyncio
async def test_admin_cannot_update_member_role(
    client,
    db_session,
):
    owner = await create_user(
        db_session,
        "owner@example.com",
    )

    admin = await create_user(
        db_session,
        "admin@example.com",
    )

    member = await create_user(
        db_session,
        "member@example.com",
    )

    organization_id = await create_organization(client, owner)

    await add_member(
        db_session,
        organization_id,
        admin,
        role="admin",
    )

    membership = await add_member(
        db_session,
        organization_id,
        member,
    )

    response = await client.patch(
        f"/api/v1/organizations/{organization_id}/members/{membership.id}/role",
        json={
            "role": "admin",
        },
        headers=auth_headers(admin),
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_owner_role_is_not_allowed_in_role_update_schema(
    client,
    db_session,
):
    owner = await create_user(
        db_session,
        "owner@example.com",
    )

    member = await create_user(
        db_session,
        "member@example.com",
    )

    organization_id = await create_organization(client, owner)

    membership = await add_member(
        db_session,
        organization_id,
        member,
    )

    response = await client.patch(
        f"/api/v1/organizations/{organization_id}/members/{membership.id}/role",
        json={
            "role": "owner",
        },
        headers=auth_headers(owner),
    )

    assert response.status_code == 422


# --------------------------------------------------
# REMOVE ORGANIZATION MEMBERS
# --------------------------------------------------

@pytest.mark.asyncio
async def test_owner_can_remove_member(
    client,
    db_session,
):
    owner = await create_user(
        db_session,
        "owner@example.com",
    )

    member = await create_user(
        db_session,
        "member@example.com",
    )

    organization_id = await create_organization(client, owner)

    membership = await add_member(
        db_session,
        organization_id,
        member,
    )

    response = await client.delete(
        f"/api/v1/organizations/{organization_id}/members/{membership.id}",
        headers=auth_headers(owner),
    )

    assert response.status_code == 200
    assert response.json()["message"]

    members_response = await client.get(
        f"/api/v1/organizations/{organization_id}/members",
        headers=auth_headers(owner),
    )

    emails = [
        item["email"]
        for item in members_response.json()
    ]

    assert "member@example.com" not in emails


@pytest.mark.asyncio
async def test_member_cannot_remove_another_member(
    client,
    db_session,
):
    owner = await create_user(
        db_session,
        "owner@example.com",
    )

    member_one = await create_user(
        db_session,
        "member1@example.com",
    )

    member_two = await create_user(
        db_session,
        "member2@example.com",
    )

    organization_id = await create_organization(client, owner)

    await add_member(
        db_session,
        organization_id,
        member_one,
    )

    membership_two = await add_member(
        db_session,
        organization_id,
        member_two,
    )

    response = await client.delete(
        f"/api/v1/organizations/{organization_id}/members/{membership_two.id}",
        headers=auth_headers(member_one),
    )

    assert response.status_code == 403


