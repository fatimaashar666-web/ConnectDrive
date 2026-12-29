
import hmac
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import decode_access_token, hash_access_token
from app.db.dependencies import get_db
from app.models.revoked_access_token import RevokedAccessToken
from app.models.user import User


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/login",
    auto_error=False,
)


async def get_current_user(
    request: Request,
    token: str | None = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    cookie_authenticated = token is None

    if cookie_authenticated:
        token = request.cookies.get(settings.ACCESS_COOKIE_NAME)

    if not token:
        raise credentials_exception

    if cookie_authenticated and request.method not in {
        "GET",
        "HEAD",
        "OPTIONS",
    }:
        csrf_cookie = request.cookies.get(settings.CSRF_COOKIE_NAME)
        csrf_header = request.headers.get("X-CSRF-Token")

        if (
            not csrf_cookie
            or not csrf_header
            or not hmac.compare_digest(csrf_cookie, csrf_header)
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF validation failed.",
            )

    try:
        decoded_token: tuple[UUID, int] = decode_access_token(token)
        user_id, token_version = decoded_token

    except (ValueError, TypeError):
        raise credentials_exception

    revoked_result = await db.execute(
        select(RevokedAccessToken.id).where(
            RevokedAccessToken.token_hash == hash_access_token(token)
        )
    )

    if revoked_result.scalar_one_or_none() is not None:
        raise credentials_exception

    user_result = await db.execute(
        select(User).where(User.id == user_id)
    )

    user = user_result.scalar_one_or_none()

    if (
        user is None
        or not user.is_active
        or user.token_version != token_version
    ):
        raise credentials_exception

    return user
