from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import create_api_key, hash_api_key
from app.models.api_key import ApiKey


async def create_app_api_key(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    user_id: UUID,
    name: str,
    key_type: str,
    expires_at: datetime | None,
) -> tuple[ApiKey, str]:
    raw_key = create_api_key(key_type)

    api_key = ApiKey(
        organization_id=organization_id,
        app_id=app_id,
        created_by_user_id=user_id,
        name=name,
        key_prefix=raw_key[:16],
        key_hash=hash_api_key(raw_key),
        key_type=key_type,
        status="active",
        expires_at=expires_at,
    )

    db.add(api_key)
    await db.commit()
    await db.refresh(api_key)

    return api_key, raw_key


async def list_app_api_keys(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    limit: int = 100,
    offset: int = 0,
) -> list[ApiKey]:
    result = await db.execute(
        select(ApiKey)
        .where(
            ApiKey.organization_id == organization_id,
            ApiKey.app_id == app_id,
        )
        .order_by(ApiKey.created_at.desc())
        .limit(limit)
        .offset(offset)
    )

    return list(result.scalars().all())


async def get_app_api_key(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    key_id: UUID,
) -> ApiKey:
    result = await db.execute(
        select(ApiKey).where(
            ApiKey.id == key_id,
            ApiKey.organization_id == organization_id,
            ApiKey.app_id == app_id,
        )
    )

    api_key = result.scalar_one_or_none()

    if api_key is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found.",
        )

    return api_key


async def revoke_app_api_key(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    key_id: UUID,
) -> ApiKey:
    api_key = await get_app_api_key(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
        key_id=key_id,
    )

    if api_key.status == "revoked":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="API key has already been revoked.",
        )

    api_key.status = "revoked"
    api_key.revoked_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(api_key)

    return api_key


async def delete_revoked_app_api_key(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    key_id: UUID,
) -> None:
    api_key = await get_app_api_key(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
        key_id=key_id,
    )
    if api_key.status != "revoked":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only revoked API keys can be permanently deleted.",
        )

    await db.delete(api_key)
    await db.commit()
