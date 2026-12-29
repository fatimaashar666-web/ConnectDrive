
import re
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.contact import Contact
from app.models.contact_identity import ContactIdentity
from app.schemas.contact_identity import ContactIdentityCreate
from app.services.web_push_crypto import encrypt_web_push_subscription


def normalize_identifier(channel: str, identifier: str) -> str:
    value = identifier.strip()

    if channel == "email":
        value = value.lower()

        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("Invalid email address.")

        return value

    if channel == "phone":
        normalized = re.sub(r"[\s().-]", "", value)

        if normalized.startswith("+"):
            digits = normalized[1:]
        else:
            digits = normalized

        if not digits.isdigit() or not 7 <= len(digits) <= 15:
            raise ValueError("Invalid phone number.")

        return normalized

    # Push tokens and external identifiers are case-sensitive.
    return value


async def get_active_contact(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    contact_id: UUID,
) -> Contact | None:
    return await db.scalar(
        select(Contact).where(
            Contact.id == contact_id,
            Contact.organization_id == organization_id,
            Contact.app_id == app_id,
            Contact.status == "active",
        )
    )


async def list_contact_identities(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    contact_id: UUID,
) -> list[ContactIdentity]:
    result = await db.scalars(
        select(ContactIdentity)
        .where(
            ContactIdentity.organization_id == organization_id,
            ContactIdentity.app_id == app_id,
            ContactIdentity.contact_id == contact_id,
        )
        .order_by(
            ContactIdentity.channel,
            ContactIdentity.created_at,
        )
    )

    return list(result.all())


async def get_contact_identity(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    contact_id: UUID,
    identity_id: UUID,
) -> ContactIdentity | None:
    return await db.scalar(
        select(ContactIdentity).where(
            ContactIdentity.id == identity_id,
            ContactIdentity.organization_id == organization_id,
            ContactIdentity.app_id == app_id,
            ContactIdentity.contact_id == contact_id,
        )
    )


async def create_contact_identity(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    contact_id: UUID,
    payload: ContactIdentityCreate,
) -> ContactIdentity:
    normalized = normalize_identifier(
        payload.channel,
        payload.identifier,
    )
    identifier = payload.identifier.strip()
    identity_metadata = payload.identity_metadata

    if payload.channel == "web_push":
        keys = payload.identity_metadata["keys"]
        identifier, identity_metadata = encrypt_web_push_subscription(
            identifier,
            {"p256dh": keys["p256dh"], "auth": keys["auth"]},
        )
        normalized = identifier

    if payload.is_primary:
        await db.execute(
            update(ContactIdentity)
            .where(
                ContactIdentity.organization_id == organization_id,
                ContactIdentity.app_id == app_id,
                ContactIdentity.contact_id == contact_id,
                ContactIdentity.channel == payload.channel,
                ContactIdentity.is_primary.is_(True),
            )
            .values(is_primary=False)
        )

    identity = ContactIdentity(
        organization_id=organization_id,
        app_id=app_id,
        contact_id=contact_id,
        channel=payload.channel,
        identifier=identifier,
        normalized_identifier=normalized,
        is_primary=payload.is_primary,
        # A valid browser PushSubscription is already authorized by the push
        # service endpoint and the proof-of-possession keys it supplies.
        is_verified=payload.channel == "web_push",
        identity_metadata=identity_metadata,
    )

    db.add(identity)
    await db.commit()
    await db.refresh(identity)

    return identity


async def set_primary_contact_identity(
    db: AsyncSession,
    identity: ContactIdentity,
) -> ContactIdentity:
    await db.execute(
        update(ContactIdentity)
        .where(
            ContactIdentity.organization_id == identity.organization_id,
            ContactIdentity.app_id == identity.app_id,
            ContactIdentity.contact_id == identity.contact_id,
            ContactIdentity.channel == identity.channel,
            ContactIdentity.id != identity.id,
        )
        .values(is_primary=False)
    )

    identity.is_primary = True

    await db.commit()
    await db.refresh(identity)

    return identity


async def delete_contact_identity(
    db: AsyncSession,
    identity: ContactIdentity,
) -> None:
    await db.delete(identity)
    await db.commit()

async def verify_contact_identity_for_testing(
    db: AsyncSession,
    identity: ContactIdentity,
) -> ContactIdentity:
    if identity.channel != "email":
        raise ValueError("Only email identities can be verified for testing.")

    identity.is_verified = True

    await db.commit()
    await db.refresh(identity)

    return identity
