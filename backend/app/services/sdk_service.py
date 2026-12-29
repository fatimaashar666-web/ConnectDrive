from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.api_key import ApiKey
from app.models.app import App
from app.models.consent_history import ConsentHistory
from app.models.contact import Contact
from app.models.contact_identity import ContactIdentity
from app.models.organization import Organization
from app.models.subscription import Subscription
from app.schemas.sdk import WebPushRegistrationRequest
from app.services.web_push_crypto import encrypt_web_push_subscription


async def register_web_push_subscription(
    db: AsyncSession,
    api_key: ApiKey,
    payload: WebPushRegistrationRequest,
) -> dict[str, UUID | str]:
    if api_key.key_type != "public":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="A public app API key is required for SDK registration.",
        )

    app = await db.scalar(
        select(App).where(
            App.id == api_key.app_id,
            App.organization_id == api_key.organization_id,
            App.status == "active",
        )
    )
    organization = await db.scalar(
        select(Organization).where(
            Organization.id == api_key.organization_id,
            Organization.status == "active",
        )
    )
    if app is None or organization is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The API key's app is unavailable.",
        )

    now = datetime.now(timezone.utc)
    contact = await db.scalar(
        select(Contact).where(
            Contact.organization_id == api_key.organization_id,
            Contact.app_id == api_key.app_id,
            Contact.external_id == payload.external_id,
            Contact.status == "active",
        )
    )
    if contact is None:
        contact = Contact(
            organization_id=api_key.organization_id,
            app_id=api_key.app_id,
            external_id=payload.external_id,
            status="active",
        )
        db.add(contact)
        await db.flush()

    endpoint_hash, encrypted_metadata = encrypt_web_push_subscription(
        payload.subscription.endpoint,
        {
            "p256dh": payload.subscription.keys.p256dh,
            "auth": payload.subscription.keys.auth,
        },
    )

    identity = await db.scalar(
        select(ContactIdentity)
        .where(
            ContactIdentity.organization_id == api_key.organization_id,
            ContactIdentity.app_id == api_key.app_id,
            ContactIdentity.channel == "web_push",
            ContactIdentity.normalized_identifier == endpoint_hash,
        )
        .with_for_update()
    )
    if identity is not None and identity.contact_id != contact.id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This browser subscription is already linked to another contact.",
        )

    await db.execute(
        update(ContactIdentity)
        .where(
            ContactIdentity.organization_id == api_key.organization_id,
            ContactIdentity.app_id == api_key.app_id,
            ContactIdentity.contact_id == contact.id,
            ContactIdentity.channel == "web_push",
            ContactIdentity.is_primary.is_(True),
        )
        .values(is_primary=False)
    )

    if identity is None:
        identity = ContactIdentity(
            organization_id=api_key.organization_id,
            app_id=api_key.app_id,
            contact_id=contact.id,
            channel="web_push",
            identifier=endpoint_hash,
            normalized_identifier=endpoint_hash,
            is_primary=True,
            is_verified=True,
            identity_metadata=encrypted_metadata,
        )
        db.add(identity)
    else:
        identity.identifier = endpoint_hash
        identity.is_primary = True
        identity.is_verified = True
        identity.identity_metadata = encrypted_metadata

    subscription = await db.scalar(
        select(Subscription)
        .where(
            Subscription.organization_id == api_key.organization_id,
            Subscription.app_id == api_key.app_id,
            Subscription.contact_id == contact.id,
            Subscription.channel == "push",
        )
        .with_for_update()
    )
    consent_changed = subscription is None or subscription.status != "subscribed"
    if subscription is None:
        subscription = Subscription(
            organization_id=api_key.organization_id,
            app_id=api_key.app_id,
            contact_id=contact.id,
            channel="push",
            status="subscribed",
            consent_source="browser_push_permission",
            consent_at=now,
            subscription_metadata={"source": "web_push_sdk"},
        )
        db.add(subscription)
        await db.flush()
    elif consent_changed:
        subscription.status = "subscribed"
        subscription.consent_source = "browser_push_permission"
        subscription.consent_at = now
        subscription.unsubscribed_at = None
        subscription.subscription_metadata = {"source": "web_push_sdk"}

    if consent_changed:
        db.add(
            ConsentHistory(
                organization_id=api_key.organization_id,
                app_id=api_key.app_id,
                contact_id=contact.id,
                channel="push",
                action="granted",
                consent_source="browser_push_permission",
                metadata_json={"source": "web_push_sdk"},
            )
        )

    api_key.last_used_at = now
    await db.commit()
    await db.refresh(contact)
    await db.refresh(identity)
    await db.refresh(subscription)

    return {
        "contact_id": contact.id,
        "identity_id": identity.id,
        "subscription_id": subscription.id,
        "status": subscription.status,
    }
