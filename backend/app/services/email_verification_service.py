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
from app.models.email_verification_token import EmailVerificationToken
from app.models.user import User
from app.services.email_service import send_email


TOKEN_EXPIRE_MINUTES = 30


# JINJA2 EMAIL TEMPLATE CONFIGURATION
TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"

jinja_env = Environment(
    loader=FileSystemLoader(TEMPLATE_DIR),
    autoescape=select_autoescape(["html", "xml"]),
)


# 1. HASH VERIFICATION TOKEN
def hash_verification_token(token: str) -> str:
    return hashlib.sha256(
        token.encode("utf-8")
    ).hexdigest()


# 2. INVALIDATE PREVIOUS TOKENS
async def invalidate_previous_tokens(
    db: AsyncSession,
    user_id: UUID,
) -> None:

    now = datetime.now(timezone.utc)

    await db.execute(
        update(EmailVerificationToken)
        .where(
            EmailVerificationToken.user_id == user_id,
            EmailVerificationToken.used_at.is_(None),
        )
        .values(expires_at=now)
    )


# 3. GENERATE VERIFICATION TOKEN
async def generate_verification_token(
    db: AsyncSession,
    user_id: UUID,
) -> tuple[str, EmailVerificationToken]:

    raw_token = secrets.token_urlsafe(32)

    token_hash = hash_verification_token(raw_token)

    verification_token = EmailVerificationToken(
        user_id=user_id,
        token_hash=token_hash,
        expires_at=datetime.now(timezone.utc)
        + timedelta(minutes=TOKEN_EXPIRE_MINUTES),
    )

    db.add(verification_token)

    await db.flush()

    return raw_token, verification_token


# 4. BUILD VERIFICATION URL
def build_verification_url(token: str) -> str:

    query_string = urlencode({
        "token": token,
    })

    return (
        f"{settings.FRONTEND_URL.rstrip('/')}"
        f"/verify-email?{query_string}"
    )


# 5. BUILD VERIFICATION EMAIL USING JINJA2
def build_verification_email(
    user: User,
    verification_url: str,
) -> str:

    template = jinja_env.get_template(
        "emails/verification.html"
    )

    return template.render(
        full_name=user.full_name,
        verification_url=verification_url,
        expires_minutes=TOKEN_EXPIRE_MINUTES,
    )


# 6. CLEANUP FAILED TOKEN
async def cleanup_failed_token(
    db: AsyncSession,
    token_id: UUID,
) -> None:

    try:
        await db.execute(
            delete(EmailVerificationToken).where(
                EmailVerificationToken.id == token_id
            )
        )

        await db.commit()

    except Exception:
        await db.rollback()
        raise


# 7. SEND VERIFICATION EMAIL
async def send_verification_email(
    db: AsyncSession,
    user: User,
) -> None:

    if user.is_email_verified:
        raise ValueError(
            "Email address is already verified."
        )

    # Expire previous verification tokens.
    await invalidate_previous_tokens(
        db=db,
        user_id=user.id,
    )

    # Generate a new verification token.
    raw_token, verification_token = (
        await generate_verification_token(
            db=db,
            user_id=user.id,
        )
    )

    # Build verification URL.
    verification_url = build_verification_url(
        raw_token
    )

    # Render verification email using Jinja2.
    html_content = build_verification_email(
        user=user,
        verification_url=verification_url,
    )

    # Save token before sending email.
    await db.commit()

    try:
        await send_email(
            to_email=user.email,
            subject="Verify your ConnectDrive email",
            html_content=html_content,
        )

    except Exception as exc:

        try:
            await cleanup_failed_token(
                db=db,
                token_id=verification_token.id,
            )

        except Exception as cleanup_exc:
            raise RuntimeError(
                "Email delivery failed and token cleanup failed."
            ) from cleanup_exc

        raise RuntimeError(
            "Unable to send verification email. "
            "Please try again later."
        ) from exc


# 8. VERIFY USER EMAIL
async def verify_user_email(
    db: AsyncSession,
    raw_token: str,
) -> bool:

    token_hash = hash_verification_token(
        raw_token
    )

    now = datetime.now(timezone.utc)

    result = await db.execute(
        select(EmailVerificationToken)
        .where(
            EmailVerificationToken.token_hash == token_hash,
            EmailVerificationToken.used_at.is_(None),
            EmailVerificationToken.expires_at > now,
        )
        .with_for_update()
    )

    verification_token = result.scalar_one_or_none()

    if verification_token is None:
        return False

    user_result = await db.execute(
        select(User).where(
            User.id == verification_token.user_id
        )
    )

    user = user_result.scalar_one_or_none()

    if user is None:
        return False

    user.is_email_verified = True
    user.email_verified_at = now

    verification_token.used_at = now

    await db.commit()

    return True
