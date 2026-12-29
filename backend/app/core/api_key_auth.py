from datetime import datetime, timezone

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_api_key
from app.db.dependencies import get_db
from app.models.api_key import ApiKey


async def get_current_api_key(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    db: AsyncSession = Depends(get_db),
) -> ApiKey:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired API key.",
        headers={"WWW-Authenticate": "APIKey"},
    )

    if not x_api_key:
        raise credentials_exception

    result = await db.execute(
        select(ApiKey).where(
            ApiKey.key_hash == hash_api_key(x_api_key),
            ApiKey.status == "active",
        )
    )

    api_key = result.scalar_one_or_none()

    if api_key is None:
        raise credentials_exception

    now = datetime.now(timezone.utc)

    if api_key.expires_at is not None:
        if api_key.expires_at <= now:
            raise credentials_exception

    return api_key
