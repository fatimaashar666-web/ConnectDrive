import secrets
import asyncio
import hashlib
import base64
import hmac
import json
import time
from urllib.parse import urlencode
from datetime import datetime, timedelta, timezone

import httpx
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Response,
    status,
    Query,
)
from fastapi.responses import RedirectResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_access_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.db.dependencies import get_db
from app.models.auth_session import AuthSession
from app.models.revoked_access_token import RevokedAccessToken
from app.models.user import User
from app.schemas.auth import (
    RegisterRequest,
    RegisterResponse,
    ResendVerificationRequest,
)
from app.schemas.password_reset import (
    ForgotPasswordRequest,
    ResetPasswordRequest,
)
from app.schemas.token import RefreshTokenRequest
from app.schemas.user import ChangePasswordRequest
from app.services.email_verification_service import (
    send_verification_email,
    verify_user_email,
)
from app.services.password_reset_service import (
    reset_user_password,
    send_password_reset_email,
)
from app.services.user_service import change_user_password


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)

GOOGLE_STATE_COOKIE = "google_oauth_state"
GOOGLE_STATE_MAX_AGE = 600
GOOGLE_AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"


def _google_redirect_uri() -> str:
    return settings.GOOGLE_REDIRECT_URI or (
        f"{settings.BACKEND_URL.rstrip('/')}/api/v1/auth/google/callback"
    )


def _sign_oauth_state(payload: dict) -> str:
    encoded_payload = base64.urlsafe_b64encode(
        json.dumps(payload, separators=(",", ":")).encode("utf-8")
    ).rstrip(b"=").decode("ascii")
    timestamp = str(int(time.time()))
    message = f"google-oauth-state:{timestamp}:{encoded_payload}".encode("ascii")
    signature = hmac.new(
        settings.SECRET_KEY.encode("utf-8"), message, hashlib.sha256
    ).digest()
    encoded_signature = base64.urlsafe_b64encode(signature).rstrip(b"=").decode("ascii")
    return f"{timestamp}.{encoded_payload}.{encoded_signature}"


def _read_oauth_state(value: str) -> dict:
    timestamp, encoded_payload, encoded_signature = value.split(".", 2)
    issued_at = int(timestamp)
    if issued_at > int(time.time()) or int(time.time()) - issued_at > GOOGLE_STATE_MAX_AGE:
        raise ValueError("Expired OAuth state")
    message = f"google-oauth-state:{timestamp}:{encoded_payload}".encode("ascii")
    expected = hmac.new(
        settings.SECRET_KEY.encode("utf-8"), message, hashlib.sha256
    ).digest()
    supplied = base64.urlsafe_b64decode(
        encoded_signature + "=" * (-len(encoded_signature) % 4)
    )
    if not hmac.compare_digest(expected, supplied):
        raise ValueError("Invalid OAuth state signature")
    payload = base64.urlsafe_b64decode(
        encoded_payload + "=" * (-len(encoded_payload) % 4)
    )
    decoded = json.loads(payload)
    if not isinstance(decoded, dict):
        raise ValueError("Invalid OAuth state payload")
    return decoded


def _safe_frontend_path(path: str | None) -> str:
    if path and path.startswith("/") and not path.startswith("//") and "\\" not in path:
        return path
    return "/dashboard"


@router.get("/google")
async def start_google_login(request: Request):
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google sign-in is not configured.",
        )

    state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode("ascii")).digest()
    ).rstrip(b"=").decode("ascii")
    next_path = _safe_frontend_path(request.query_params.get("next"))
    signed_state = _sign_oauth_state({
        "state": state,
        "nonce": nonce,
        "verifier": verifier,
        "next": next_path,
    })

    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": _google_redirect_uri(),
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "nonce": nonce,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    response = RedirectResponse(
        f"{GOOGLE_AUTHORIZE_URL}?{urlencode(params)}",
        status_code=status.HTTP_302_FOUND,
    )
    response.set_cookie(
        key=GOOGLE_STATE_COOKIE,
        value=signed_state,
        max_age=GOOGLE_STATE_MAX_AGE,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="none",
        path="/api/v1/auth/google",
    )
    return response


@router.get("/google/callback")
async def google_login_callback(
    request: Request,
    db: AsyncSession = Depends(get_db),
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
):
    frontend_login = f"{settings.FRONTEND_URL.rstrip('/')}/login"
    state_cookie = request.cookies.get(GOOGLE_STATE_COOKIE)

    def failed_login(reason: str = "google") -> RedirectResponse:
        response = RedirectResponse(
            f"{frontend_login}?auth_error={reason}",
            status_code=status.HTTP_303_SEE_OTHER,
        )
        response.delete_cookie(
            GOOGLE_STATE_COOKIE,
            path="/api/v1/auth/google",
            secure=settings.COOKIE_SECURE,
            samesite="none",
        )
        return response

    if error or not code or not state or not state_cookie:
        return failed_login("cancelled" if error == "access_denied" else "google")

    try:
        oauth_state = _read_oauth_state(state_cookie)
    except (ValueError, TypeError, json.JSONDecodeError):
        return failed_login()

    if not secrets.compare_digest(str(oauth_state.get("state", "")), state):
        return failed_login()

    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        return failed_login("google_config")

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            token_response = await client.post(
                GOOGLE_TOKEN_URL,
                data={
                    "code": code,
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "redirect_uri": _google_redirect_uri(),
                    "grant_type": "authorization_code",
                    "code_verifier": oauth_state["verifier"],
                },
            )
            token_response.raise_for_status()
            token_data = token_response.json()
        google_info = await asyncio.to_thread(
            id_token.verify_oauth2_token,
            token_data["id_token"],
            GoogleRequest(),
            settings.GOOGLE_CLIENT_ID,
        )
    except (httpx.HTTPError, KeyError, ValueError, TypeError):
        return failed_login()
    except Exception:
        return failed_login()

    if (
        google_info.get("nonce") != oauth_state.get("nonce")
        or not google_info.get("email_verified")
        or not google_info.get("email")
        or not google_info.get("sub")
    ):
        return failed_login()

    email = str(google_info["email"]).strip().lower()
    result = await db.execute(
        select(User).where(func.lower(User.email) == email)
    )
    user = result.scalar_one_or_none()
    now = datetime.now(timezone.utc)

    if user is None:
        name = str(google_info.get("name") or email.split("@", 1)[0]).strip()
        user = User(
            email=email,
            password_hash=hash_password(secrets.token_urlsafe(48)),
            full_name=name[:150] or email,
            is_email_verified=True,
            email_verified_at=now,
        )
        db.add(user)
        try:
            await db.flush()
        except IntegrityError:
            await db.rollback()
            return failed_login()
    elif not user.is_active:
        return failed_login()
    elif not user.is_email_verified:
        user.is_email_verified = True
        user.email_verified_at = now

    user.last_login_at = now
    access_token = create_access_token(
        user.id,
        email_verified=user.is_email_verified,
        token_version=user.token_version,
    )
    refresh_token = create_refresh_token()
    db.add(AuthSession(
        user_id=user.id,
        refresh_token_hash=hash_refresh_token(refresh_token),
        expires_at=now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    ))
    await db.commit()

    response = RedirectResponse(
        f"{settings.FRONTEND_URL.rstrip('/')}{_safe_frontend_path(oauth_state.get('next'))}",
        status_code=status.HTTP_303_SEE_OTHER,
    )
    set_auth_cookies(response, access_token, refresh_token)
    response.delete_cookie(
        GOOGLE_STATE_COOKIE,
        path="/api/v1/auth/google",
        secure=settings.COOKIE_SECURE,
        samesite="none",
    )
    return response


def set_auth_cookies(
    response: Response,
    access_token: str,
    refresh_token: str,
) -> str:
    access_max_age = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    refresh_max_age = settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400

    csrf_token = secrets.token_urlsafe(32)

    common_options = {
        "secure": settings.COOKIE_SECURE,
        "samesite": settings.COOKIE_SAMESITE,
        "domain": settings.COOKIE_DOMAIN,
    }

    response.set_cookie(
        key=settings.ACCESS_COOKIE_NAME,
        value=access_token,
        max_age=access_max_age,
        httponly=True,
        path="/",
        **common_options,
    )

    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=refresh_max_age,
        httponly=True,
        path="/api/v1/auth",
        **common_options,
    )

    response.set_cookie(
        key=settings.CSRF_COOKIE_NAME,
        value=csrf_token,
        max_age=refresh_max_age,
        httponly=False,
        path="/",
        **common_options,
    )

    return csrf_token


def clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(
        key=settings.ACCESS_COOKIE_NAME,
        path="/",
        domain=settings.COOKIE_DOMAIN,
    )

    response.delete_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        path="/api/v1/auth",
        domain=settings.COOKIE_DOMAIN,
    )

    response.delete_cookie(
        key=settings.CSRF_COOKIE_NAME,
        path="/",
        domain=settings.COOKIE_DOMAIN,
    )


def validate_csrf(request: Request) -> None:
    csrf_cookie = request.cookies.get(
        settings.CSRF_COOKIE_NAME
    )
    csrf_header = request.headers.get("X-CSRF-Token")

    if (
        not csrf_cookie
        or not csrf_header
        or not secrets.compare_digest(
            csrf_cookie,
            csrf_header,
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="CSRF validation failed.",
        )


# REGISTER
@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    response_model=RegisterResponse,
)
async def register(
    data: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(User).filter_by(email=data.email)
    )

    if result.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        full_name=data.full_name,
    )

    db.add(user)

    try:
        await db.commit()
        await db.refresh(user)

    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    try:
        await send_verification_email(
            db=db,
            user=user,
        )
    except RuntimeError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Account created, but verification email "
                "could not be sent. Please try again later."
            ),
        )

    return {
        "message": (
            "Account created successfully. "
            "Please verify your email address."
        ),
        "user": {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "is_active": user.is_active,
            "is_email_verified": user.is_email_verified,
        },
    }


# LOGIN
@router.post("/login")
async def login(
    request: Request,
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(User).filter_by(
            email=form_data.username.lower().strip()
        )
    )

    user = result.scalar_one_or_none()

    if (
        user is None
        or not user.is_active
        or not verify_password(
            form_data.password,
            user.password_hash,
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your email address before logging in.",
        )

    now = datetime.now(timezone.utc)
    user.last_login_at = now

    access_token = create_access_token(
        user.id,
        email_verified=user.is_email_verified,
        token_version=user.token_version,
    )

    refresh_token = create_refresh_token()

    auth_session = AuthSession(
        user_id=user.id,
        refresh_token_hash=hash_refresh_token(refresh_token),
        expires_at=(
            now + timedelta(
                days=settings.REFRESH_TOKEN_EXPIRE_DAYS
            )
        ),
    )

    db.add(auth_session)
    await db.commit()
    print(
        "AUTH TRANSPORT:",
        repr(request.headers.get("X-Auth-Transport"))
    )
    if request.headers.get("X-Auth-Transport") == "cookie":
        csrf_token = set_auth_cookies(
            response,
            access_token,
            refresh_token,
        )

        return {
            "message": "Login successful.",
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "csrf_token": csrf_token,
        }

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }


# RESEND VERIFICATION EMAIL
@router.post("/resend-verification")
async def resend_verification(
    data: ResendVerificationRequest,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(User).filter_by(email=data.email)
    )

    user = result.scalar_one_or_none()

    generic_response = {
        "message": (
            "If an unverified account exists for this email, "
            "a verification email will be sent."
        )
    }

    if user is None or user.is_email_verified:
        return generic_response

    try:
        await send_verification_email(
            db=db,
            user=user,
        )
    except RuntimeError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Unable to send the verification email "
                "right now. Please try again later."
            ),
        )

    return generic_response

# VERIFY EMAIL
@router.get("/verify-email")
async def verify_email(
    token: str = Query(..., min_length=1),
    db: AsyncSession = Depends(get_db),
):
    try:
        verification_successful = await verify_user_email(
            db=db,
            raw_token=token,
        )
    except Exception:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to verify email. Please try again.",
        )

    if not verification_successful:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid, expired, or already used verification token.",
        )

    return {
        "message": "Email verified successfully."
    }


# FORGOT PASSWORD
@router.post("/forgot-password")
async def forgot_password(
    data: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(User).where(
            User.email == str(data.email).strip().lower()
        )
    )

    user = result.scalar_one_or_none()

    generic_response = {
        "message": (
            "If an active account exists for this email, "
            "a password reset email will be sent."
        )
    }

    if user is None or not user.is_active:
        return generic_response

    try:
        await send_password_reset_email(
            db=db,
            user=user,
        )
    except RuntimeError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Unable to send the password reset email. "
                "Please try again later."
            ),
        )

    return generic_response


# RESET PASSWORD
@router.post("/reset-password")
async def reset_password(
    data: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    try:
        reset_successful = await reset_user_password(
            db=db,
            raw_token=data.token,
            new_password=data.new_password,
        )
    except Exception:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to reset password. Please try again.",
        )

    if not reset_successful:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid, expired, or already used reset token.",
        )

    return {
        "message": "Password has been reset successfully."
    }


# LOGOUT
@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    data: RefreshTokenRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    authorization = request.headers.get("Authorization", "")

    if authorization.lower().startswith("bearer "):
        access_token = authorization[7:].strip()
        cookie_authenticated = False
    else:
        access_token = request.cookies.get(
            settings.ACCESS_COOKIE_NAME
        )
        cookie_authenticated = True

    if access_token:
        now = datetime.now(timezone.utc)

        revoked_token = RevokedAccessToken(
            user_id=current_user.id,
            token_hash=hash_access_token(access_token),
            expires_at=(
                now + timedelta(
                    minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
                )
            ),
        )

        db.add(revoked_token)

    if cookie_authenticated:
        refresh_token = request.cookies.get(
            settings.REFRESH_COOKIE_NAME
        )
    else:
        refresh_token = (
            data.refresh_token if data is not None else None
        )

    if refresh_token:
        result = await db.execute(
            select(AuthSession)
            .where(
                AuthSession.user_id == current_user.id,
                AuthSession.refresh_token_hash
                == hash_refresh_token(refresh_token),
                AuthSession.revoked_at.is_(None),
            )
            .with_for_update()
        )

        refresh_session = result.scalar_one_or_none()

        if refresh_session is not None:
            refresh_session.revoked_at = datetime.now(timezone.utc)

    await db.commit()

    if cookie_authenticated:
        clear_auth_cookies(response)

    return {
        "message": "Successfully logged out."
    }


# CHANGE PASSWORD
@router.post("/me/change-password")
async def change_my_password(
    data: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        result = await change_user_password(
            db=db,
            user_id=current_user.id,
            current_password=data.current_password,
            new_password=data.new_password,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    return {
        "message": "Password changed successfully."
    }


# REFRESH ACCESS TOKEN
@router.post("/refresh")
async def refresh_access_token(
    request: Request,
    response: Response,
    data: RefreshTokenRequest | None = None,
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)

    if data is None:
        cookie_authenticated = True

        cookie_refresh_token = request.cookies.get(
            settings.REFRESH_COOKIE_NAME
        )

        if not cookie_refresh_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token is required.",
            )

        validate_csrf(request)
        raw_refresh_token = cookie_refresh_token

    else:
        cookie_authenticated = False
        raw_refresh_token = data.refresh_token

    if not raw_refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token is required.",
        )

    token_hash = hash_refresh_token(raw_refresh_token)

    result = await db.execute(
        select(AuthSession)
        .where(
            AuthSession.refresh_token_hash == token_hash
        )
        .with_for_update()
    )

    session = result.scalar_one_or_none()

    if (
        session is None
        or session.revoked_at is not None
        or session.expires_at <= now
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        )

    user_result = await db.execute(
        select(User).where(User.id == session.user_id)
    )

    user = user_result.scalar_one_or_none()

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token.",
        )

    session.revoked_at = now
    session.last_used_at = now

    new_refresh_token = create_refresh_token()

    new_access_token = create_access_token(
        user.id,
        email_verified=user.is_email_verified,
        token_version=user.token_version,
    )

    new_session = AuthSession(
        user_id=user.id,
        refresh_token_hash=hash_refresh_token(new_refresh_token),
        expires_at=(
            now + timedelta(
                days=settings.REFRESH_TOKEN_EXPIRE_DAYS
            )
        ),
    )

    db.add(new_session)
    await db.commit()

    if cookie_authenticated:
        csrf_token = set_auth_cookies(
            response,
            new_access_token,
            new_refresh_token,
        )

        return {
            "message": "Tokens refreshed successfully.",
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            "csrf_token": csrf_token,
        }

    return {
        "access_token": new_access_token,
        "refresh_token": new_refresh_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    }
