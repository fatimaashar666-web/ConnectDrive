from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.models.user import User
from app.models.auth_session import AuthSession
from app.models.revoked_access_token import RevokedAccessToken

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    hash_refresh_token,
)


BASE_URL = "/api/v1/auth"
TEST_PASSWORD = "StrongTestPassword123!"


async def create_user(
    db_session,
    email="auth-test@example.com",
    password=TEST_PASSWORD,
    verified=True,
    active=True,
):
    user = User(
        email=email,
        password_hash=hash_password(password),
        full_name="Test User",
        is_active=active,
        is_email_verified=verified,
    )

    db_session.add(user)
    await db_session.flush()

    return user


# --------------------------------------------------
# REGISTRATION
# --------------------------------------------------

@pytest.mark.asyncio
async def test_register_user(client, monkeypatch):
    async def fake_send_verification_email(db, user):
        return None

    monkeypatch.setattr(
        "app.routers.auth.send_verification_email",
        fake_send_verification_email,
    )

    response = await client.post(
        f"{BASE_URL}/register",
        json={
            "email": "register-test@example.com",
            "password": TEST_PASSWORD,
            "full_name": "Registration Test",
        },
    )

    assert response.status_code == 201

    body = response.json()

    assert body["user"]["email"] == "register-test@example.com"
    assert body["user"]["full_name"] == "Registration Test"
    assert body["user"]["is_active"] is True
    assert body["user"]["is_email_verified"] is False


@pytest.mark.asyncio
async def test_register_duplicate_email(client, monkeypatch):
    async def fake_send_verification_email(db, user):
        return None

    monkeypatch.setattr(
        "app.routers.auth.send_verification_email",
        fake_send_verification_email,
    )

    payload = {
        "email": "duplicate-test@example.com",
        "password": TEST_PASSWORD,
        "full_name": "Duplicate Test",
    }

    first_response = await client.post(
        f"{BASE_URL}/register",
        json=payload,
    )

    second_response = await client.post(
        f"{BASE_URL}/register",
        json=payload,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


@pytest.mark.asyncio
async def test_register_email_provider_failure(client, monkeypatch):
    async def fake_send_verification_email(db, user):
        raise RuntimeError("Email provider unavailable")

    monkeypatch.setattr(
        "app.routers.auth.send_verification_email",
        fake_send_verification_email,
    )

    response = await client.post(
        f"{BASE_URL}/register",
        json={
            "email": "email-failure@example.com",
            "password": TEST_PASSWORD,
            "full_name": "Email Failure",
        },
    )

    assert response.status_code == 503


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

@pytest.mark.asyncio
async def test_login_success(client, db_session):
    user = await create_user(
        db_session,
        email="login-success@example.com",
        verified=True,
    )

    response = await client.post(
        f"{BASE_URL}/login",
        data={
            "username": user.email,
            "password": TEST_PASSWORD,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["access_token"]
    assert body["refresh_token"]
    assert body["token_type"] == "bearer"
    assert body["expires_in"] > 0

    session = await db_session.scalar(
        select(AuthSession).where(
            AuthSession.user_id == user.id
        )
    )

    assert session is not None
    assert session.refresh_token_hash == hash_refresh_token(
        body["refresh_token"]
    )


@pytest.mark.asyncio
async def test_login_wrong_password(client, db_session):
    user = await create_user(
        db_session,
        email="login-wrong-password@example.com",
    )

    response = await client.post(
        f"{BASE_URL}/login",
        data={
            "username": user.email,
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_unknown_email(client):
    response = await client.post(
        f"{BASE_URL}/login",
        data={
            "username": "unknown-login@example.com",
            "password": TEST_PASSWORD,
        },
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_unverified_email(client, db_session):
    user = await create_user(
        db_session,
        email="unverified-login@example.com",
        verified=False,
    )

    response = await client.post(
        f"{BASE_URL}/login",
        data={
            "username": user.email,
            "password": TEST_PASSWORD,
        },
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_login_inactive_user(client, db_session):
    user = await create_user(
        db_session,
        email="inactive-login@example.com",
        active=False,
    )

    response = await client.post(
        f"{BASE_URL}/login",
        data={
            "username": user.email,
            "password": TEST_PASSWORD,
        },
    )

    assert response.status_code == 401


# --------------------------------------------------
# RESEND EMAIL VERIFICATION
# --------------------------------------------------

@pytest.mark.asyncio
async def test_resend_verification_for_unverified_user(
    client,
    db_session,
    monkeypatch,
):
    user = await create_user(
        db_session,
        email="resend-test@example.com",
        verified=False,
    )

    calls = []

    async def fake_send_verification_email(db, user):
        calls.append(user.email)

    monkeypatch.setattr(
        "app.routers.auth.send_verification_email",
        fake_send_verification_email,
    )

    response = await client.post(
        f"{BASE_URL}/resend-verification",
        json={"email": user.email},
    )

    assert response.status_code == 200
    assert calls == [user.email]


@pytest.mark.asyncio
async def test_resend_verification_unknown_email(
    client,
    monkeypatch,
):
    async def fake_send_verification_email(db, user):
        raise AssertionError("Email should not be sent")

    monkeypatch.setattr(
        "app.routers.auth.send_verification_email",
        fake_send_verification_email,
    )

    response = await client.post(
        f"{BASE_URL}/resend-verification",
        json={"email": "missing-resend@example.com"},
    )

    assert response.status_code == 200


# --------------------------------------------------
# EMAIL VERIFICATION
# --------------------------------------------------

@pytest.mark.asyncio
async def test_verify_email_success(client, monkeypatch):
    async def fake_verify_user_email(db, raw_token):
        assert raw_token == "valid-verification-token"
        return True

    monkeypatch.setattr(
        "app.routers.auth.verify_user_email",
        fake_verify_user_email,
    )

    response = await client.get(
        f"{BASE_URL}/verify-email",
        params={"token": "valid-verification-token"},
    )

    assert response.status_code == 200


@pytest.mark.asyncio
async def test_verify_email_invalid_token(client, monkeypatch):
    async def fake_verify_user_email(db, raw_token):
        return False

    monkeypatch.setattr(
        "app.routers.auth.verify_user_email",
        fake_verify_user_email,
    )

    response = await client.get(
        f"{BASE_URL}/verify-email",
        params={"token": "invalid-token"},
    )

    assert response.status_code == 400


# --------------------------------------------------
# FORGOT PASSWORD
# --------------------------------------------------

@pytest.mark.asyncio
async def test_forgot_password_existing_user(
    client,
    db_session,
    monkeypatch,
):
    user = await create_user(
        db_session,
        email="forgot-password@example.com",
    )

    calls = []

    async def fake_send_password_reset_email(db, user):
        calls.append(user.email)

    monkeypatch.setattr(
        "app.routers.auth.send_password_reset_email",
        fake_send_password_reset_email,
    )

    response = await client.post(
        f"{BASE_URL}/forgot-password",
        json={"email": user.email},
    )

    assert response.status_code == 200
    assert calls == [user.email]


@pytest.mark.asyncio
async def test_forgot_password_unknown_user(
    client,
    monkeypatch,
):
    async def fake_send_password_reset_email(db, user):
        raise AssertionError("Email should not be sent")

    monkeypatch.setattr(
        "app.routers.auth.send_password_reset_email",
        fake_send_password_reset_email,
    )

    response = await client.post(
        f"{BASE_URL}/forgot-password",
        json={"email": "missing-forgot@example.com"},
    )

    assert response.status_code == 200


# --------------------------------------------------
# RESET PASSWORD
# --------------------------------------------------

@pytest.mark.asyncio
async def test_reset_password_success(client, monkeypatch):
    calls = []

    async def fake_reset_user_password(
        db,
        raw_token,
        new_password,
    ):
        calls.append((raw_token, new_password))
        return True

    monkeypatch.setattr(
        "app.routers.auth.reset_user_password",
        fake_reset_user_password,
    )

    response = await client.post(
        f"{BASE_URL}/reset-password",
        json={
            "token": "valid-reset-token",
            "new_password": "NewStrongPassword123!",
        },
    )

    assert response.status_code == 200
    assert calls == [
        ("valid-reset-token", "NewStrongPassword123!")
    ]


@pytest.mark.asyncio
async def test_reset_password_invalid_token(client, monkeypatch):
    async def fake_reset_user_password(
        db,
        raw_token,
        new_password,
    ):
        return False

    monkeypatch.setattr(
        "app.routers.auth.reset_user_password",
        fake_reset_user_password,
    )

    response = await client.post(
        f"{BASE_URL}/reset-password",
        json={
            "token": "invalid-reset-token",
            "new_password": "NewStrongPassword123!",
        },
    )

    assert response.status_code == 400


# --------------------------------------------------
# REFRESH TOKEN
# --------------------------------------------------

@pytest.mark.asyncio
async def test_refresh_token_rotation(client, db_session):
    user = await create_user(
        db_session,
        email="refresh-test@example.com",
    )

    old_refresh_token = "old-refresh-token-for-testing"

    old_session = AuthSession(
        user_id=user.id,
        refresh_token_hash=hash_refresh_token(
            old_refresh_token
        ),
        expires_at=(
            datetime.now(timezone.utc)
            + timedelta(days=2)
        ),
    )

    db_session.add(old_session)
    await db_session.flush()

    response = await client.post(
        f"{BASE_URL}/refresh",
        json={"refresh_token": old_refresh_token},
    )

    assert response.status_code == 200

    body = response.json()

    assert body["access_token"]
    assert body["refresh_token"]
    assert body["refresh_token"] != old_refresh_token

    await db_session.refresh(old_session)

    assert old_session.revoked_at is not None

    new_session = await db_session.scalar(
        select(AuthSession).where(
            AuthSession.refresh_token_hash
            == hash_refresh_token(body["refresh_token"])
        )
    )

    assert new_session is not None
    assert new_session.revoked_at is None


@pytest.mark.asyncio
async def test_refresh_token_reuse_rejected(client, db_session):
    user = await create_user(
        db_session,
        email="refresh-reuse@example.com",
    )

    old_refresh_token = "refresh-token-reuse-test"

    old_session = AuthSession(
        user_id=user.id,
        refresh_token_hash=hash_refresh_token(
            old_refresh_token
        ),
        expires_at=(
            datetime.now(timezone.utc)
            + timedelta(days=2)
        ),
    )

    db_session.add(old_session)
    await db_session.flush()

    # First request rotates the token.
    first_response = await client.post(
        f"{BASE_URL}/refresh",
        json={"refresh_token": old_refresh_token},
    )

    assert first_response.status_code == 200

    # Reusing the old token must fail.
    second_response = await client.post(
        f"{BASE_URL}/refresh",
        json={"refresh_token": old_refresh_token},
    )

    assert second_response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_expired_token_rejected(client, db_session):
    user = await create_user(
        db_session,
        email="refresh-expired@example.com",
    )

    expired_token = "expired-refresh-token"

    db_session.add(
        AuthSession(
            user_id=user.id,
            refresh_token_hash=hash_refresh_token(
                expired_token
            ),
            expires_at=(
                datetime.now(timezone.utc)
                - timedelta(days=1)
            ),
        )
    )

    await db_session.flush()

    response = await client.post(
        f"{BASE_URL}/refresh",
        json={"refresh_token": expired_token},
    )

    assert response.status_code == 401


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@pytest.mark.asyncio
async def test_logout_revokes_access_token(client, db_session):
    user = await create_user(
        db_session,
        email="logout-test@example.com",
    )

    access_token = create_access_token(user.id, email_verified=True, token_version=0)

    response = await client.post(
        f"{BASE_URL}/logout",
        headers={
            "Authorization": f"Bearer {access_token}"
        },
    )

    assert response.status_code == 200

    revoked_token = await db_session.scalar(
        select(RevokedAccessToken).where(
            RevokedAccessToken.user_id == user.id
        )
    )

    assert revoked_token is not None

    # The same access token must no longer authenticate.
    second_response = await client.post(
        f"{BASE_URL}/logout",
        headers={
            "Authorization": f"Bearer {access_token}"
        },
    )

    assert second_response.status_code == 401


@pytest.mark.asyncio
async def test_logout_without_token_rejected(client):
    response = await client.post(
        f"{BASE_URL}/logout"
    )

    assert response.status_code == 401


