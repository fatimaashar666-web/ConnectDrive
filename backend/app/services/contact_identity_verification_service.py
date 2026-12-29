import hashlib
import html
import secrets
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.contact_identity import ContactIdentity
from app.models.contact_identity_verification_token import ContactIdentityVerificationToken
from app.services.email_service import send_email


TOKEN_EXPIRE_MINUTES = 30


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


async def send_contact_identity_verification(
    db: AsyncSession,
    identity: ContactIdentity,
) -> None:
    if identity.channel != "email":
        raise ValueError("Only email identities can be verified by email.")
    if identity.is_verified:
        raise ValueError("This email address is already verified.")

    now = datetime.now(timezone.utc)
    await db.execute(
        update(ContactIdentityVerificationToken)
        .where(
            ContactIdentityVerificationToken.identity_id == identity.id,
            ContactIdentityVerificationToken.used_at.is_(None),
        )
        .values(expires_at=now)
    )

    raw_token = secrets.token_urlsafe(32)
    verification_token = ContactIdentityVerificationToken(
        identity_id=identity.id,
        token_hash=_hash_token(raw_token),
        expires_at=now + timedelta(minutes=TOKEN_EXPIRE_MINUTES),
    )
    db.add(verification_token)
    await db.commit()
    await db.refresh(verification_token)

    query = urlencode({"token": raw_token})
    verification_url = (
        f"{settings.FRONTEND_URL.rstrip('/')}/verify-contact-email?{query}"
    )
    safe_url = html.escape(verification_url, quote=True)
    safe_email = html.escape(identity.identifier)
    html_content = f"""
    <main style="font-family:Arial,sans-serif;line-height:1.6;color:#172033">
      <h1>Verify your email address</h1>
      <p>Confirm that {safe_email} can receive email notifications from ConnectDrive.</p>
      <p><a href="{safe_url}" style="display:inline-block;padding:12px 20px;background:#2563eb;color:#fff;text-decoration:none;border-radius:6px">Verify email address</a></p>
      <p>This link expires in {TOKEN_EXPIRE_MINUTES} minutes. If you did not request this, you can ignore this email.</p>
    </main>
    """

    try:
        await send_email(
            to_email=identity.identifier,
            subject="Verify your ConnectDrive contact email",
            html_content=html_content,
        )
    except Exception as exc:
        await db.execute(
            delete(ContactIdentityVerificationToken).where(
                ContactIdentityVerificationToken.id == verification_token.id
            )
        )
        await db.commit()
        raise RuntimeError("Unable to send the email verification message.") from exc


async def verify_contact_identity_email(
    db: AsyncSession,
    raw_token: str,
) -> bool:
    now = datetime.now(timezone.utc)
    token = await db.scalar(
        select(ContactIdentityVerificationToken)
        .where(
            ContactIdentityVerificationToken.token_hash == _hash_token(raw_token),
            ContactIdentityVerificationToken.used_at.is_(None),
            ContactIdentityVerificationToken.expires_at > now,
        )
        .with_for_update()
    )
    if token is None:
        return False

    identity = await db.scalar(
        select(ContactIdentity)
        .where(ContactIdentity.id == token.identity_id)
        .with_for_update()
    )
    if identity is None or identity.channel != "email":
        return False

    identity.is_verified = True
    token.used_at = now
    await db.commit()
    return True
