import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from uuid import UUID

from jinja2 import Environment, FileSystemLoader, select_autoescape
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import hash_password
from app.models.password_reset_token import PasswordResetToken
from app.models.user import User
from app.models.auth_session import AuthSession
from app.services.email_service import send_email


TOKEN_EXPIRE_MINUTES = 30


# JINJA2 EMAIL TEMPLATE CONFIGURATION
TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"

jinja_env = Environment(
    loader=FileSystemLoader(TEMPLATE_DIR),
    autoescape=select_autoescape(["html", "xml"]),
)


# 1. HASH PASSWORD RESET TOKEN
def hash_reset_token(token: str) -> str:
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


# 2. INVALIDATE PREVIOUS RESET TOKENS
async def invalidate_previous_tokens(
    db: AsyncSession,
    user_id: UUID,
) -> None:

    now = datetime.now(timezone.utc)

    await db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user_id,
            PasswordResetToken.used_at.is_(None),
        )
        .values(expires_at=now)
    )


# 3. GENERATE PASSWORD RESET TOKEN
async def generate_reset_token(
    db: AsyncSession,
    user_id: UUID,
) -> tuple[str, PasswordResetToken]:

    raw_token = secrets.token_urlsafe(32)

    token_hash = hash_reset_token(raw_token)

    reset_token = PasswordResetToken(
        user_id=user_id,
        token_hash=token_hash,
        expires_at=(
            datetime.now(timezone.utc)
            + timedelta(minutes=TOKEN_EXPIRE_MINUTES)
        ),
    )

    db.add(reset_token)

    await db.flush()

    return raw_token, reset_token


# 4. BUILD PASSWORD RESET URL
def build_reset_url(token: str) -> str:

    query_string = urlencode({
        "token": token,
    })

    return (
        f"{settings.FRONTEND_URL.rstrip('/')}"
        f"/reset-password?{query_string}"
    )


# 5. BUILD PASSWORD RESET EMAIL USING JINJA2
def build_reset_email(
    user: User,
    reset_url: str,
) -> str:

    template = jinja_env.get_template(
        "emails/password_reset.html"
    )

    return template.render(
        full_name=user.full_name,
        reset_url=reset_url,
        expires_minutes=TOKEN_EXPIRE_MINUTES,
    )


# 6. CLEANUP FAILED TOKEN
async def cleanup_failed_token(
    db: AsyncSession,
    token_id: UUID,
) -> None:

    try:
        await db.execute(
            delete(PasswordResetToken).where(
                PasswordResetToken.id == token_id
            )
        )

        await db.commit()

    except Exception:
        await db.rollback()
        raise


# 7. SEND PASSWORD RESET EMAIL
async def send_password_reset_email(
    db: AsyncSession,
    user: User,
) -> None:

    # Invalidate previous unused reset tokens.
    await invalidate_previous_tokens(
        db=db,
        user_id=user.id,
    )

    # Generate a new reset token.
    raw_token, reset_token = (
        await generate_reset_token(
            db=db,
            user_id=user.id,
        )
    )

    # Build reset URL.
    reset_url = build_reset_url(raw_token)

    # Render email using Jinja2.
    html_content = build_reset_email(
        user=user,
        reset_url=reset_url,
    )

    # Save token before sending email.
    await db.commit()

    try:
        await send_email(
            to_email=user.email,
            subject="Reset your ConnectDrive password",
            html_content=html_content,
        )

    except Exception as exc:

        try:
            await cleanup_failed_token(
                db=db,
                token_id=reset_token.id,
            )

        except Exception as cleanup_exc:
            raise RuntimeError(
                "Email delivery failed and token cleanup failed."
            ) from cleanup_exc

        raise RuntimeError(
            "Unable to send password reset email. "
            "Please try again later."
        ) from exc


# 8. RESET USER PASSWORD
async def reset_user_password(
    db: AsyncSession,
    raw_token: str,
    new_password: str,
) -> bool:

    token_hash = hash_reset_token(raw_token)

    now = datetime.now(timezone.utc)

    result = await db.execute(
        select(PasswordResetToken)
        .where(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > now,
        )
        .with_for_update()
    )

    reset_token = result.scalar_one_or_none()

    if reset_token is None:
        return False

    user_result = await db.execute(
        select(User)
        .where(User.id == reset_token.user_id)
        .with_for_update()
    )

    user = user_result.scalar_one_or_none()

    if user is None:
        return False

    # Update password using the existing password hashing function.
    user.password_hash = hash_password(new_password)
    user.token_version += 1

    # Mark reset token as used.
    reset_token.used_at = now

    # Invalidate other outstanding reset tokens for this user.
    await db.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.id != reset_token.id,
            PasswordResetToken.used_at.is_(None),
        )
        .values(expires_at=now)
)

    # Revoke all existing refresh-token sessions.
    await db.execute(
        update(AuthSession)
        .where(
            AuthSession.user_id == user.id,
            AuthSession.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )

    await db.commit()
    return True
