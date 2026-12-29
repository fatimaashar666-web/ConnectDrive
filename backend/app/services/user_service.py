
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import hash_password, verify_password
from app.models.auth_session import AuthSession
from app.models.user import User
from app.schemas.user import UserUpdate


async def get_user_by_id(
    db: AsyncSession,
    user_id: UUID,
) -> User | None:
    result = await db.execute(
        select(User).where(User.id == user_id)
    )

    return result.scalar_one_or_none()


async def update_user_profile(
    db: AsyncSession,
    user_id: UUID,
    data: UserUpdate,
) -> User | None:
    user = await get_user_by_id(db, user_id)

    if user is None:
        return None

    user.full_name = data.full_name.strip()

    await db.commit()
    await db.refresh(user)

    return user


async def change_user_password(
    db: AsyncSession,
    user_id: UUID,
    current_password: str,
    new_password: str,
) -> bool | None:
    user = await get_user_by_id(db, user_id)

    if user is None:
        return None

    if not verify_password(current_password, user.password_hash):
        raise ValueError("Current password is incorrect.")

    now = datetime.now(timezone.utc)

    user.password_hash = hash_password(new_password)

    # Invalidate all previously issued access tokens.
    user.token_version += 1

    # Revoke all active refresh-token sessions.
    await db.execute(
        update(AuthSession)
        .where(
            AuthSession.user_id == user_id,
            AuthSession.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )

    await db.commit()

    return True
