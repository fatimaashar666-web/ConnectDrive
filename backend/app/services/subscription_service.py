
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.consent_history import ConsentHistory
from app.models.contact import Contact
from app.models.subscription import Subscription
from app.schemas.subscription import (
    SubscriptionCreate,
    SubscriptionUpdate,
)


async def get_active_contact(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    contact_id: UUID,
) -> Contact | None:
    result = await db.execute(
        select(Contact).where(
            Contact.id == contact_id,
            Contact.organization_id == organization_id,
            Contact.app_id == app_id,
            Contact.status == "active",
        )
    )
    return result.scalar_one_or_none()


async def record_consent_history(
    db: AsyncSession,
    subscription: Subscription,
    action: str,
    consent_source: str,
    metadata: dict | None = None,
) -> None:
    history = ConsentHistory(
        organization_id=subscription.organization_id,
        app_id=subscription.app_id,
        contact_id=subscription.contact_id,
        channel=subscription.channel,
        action=action,
        consent_source=consent_source.strip(),
        metadata_json=metadata or {},
    )
    db.add(history)


async def create_subscription(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    contact_id: UUID,
    data: SubscriptionCreate,
) -> Subscription:
    now = datetime.now(timezone.utc)
    consent_source = data.consent_source or ""

    if data.status == "subscribed":
        if not consent_source or not consent_source.strip():
            raise ValueError("A consent source is required.")

    subscription = Subscription(
        organization_id=organization_id,
        app_id=app_id,
        contact_id=contact_id,
        channel=data.channel,
        status=data.status,
        consent_source=(
            data.consent_source.strip()
            if data.consent_source
            else None
        ),
        consent_at=now if data.status == "subscribed" else None,
        unsubscribed_at=None,
        subscription_metadata=data.subscription_metadata,
    )

    try:
        db.add(subscription)
        await db.flush()

        if data.status == "subscribed":
            await record_consent_history(
                db,
                subscription,
                action="granted",
                consent_source=consent_source,
                metadata=data.subscription_metadata,
            )

        await db.commit()
        await db.refresh(subscription)

    except Exception:
        await db.rollback()
        raise

    return subscription


async def list_subscriptions(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    contact_id: UUID,
) -> list[Subscription]:
    result = await db.execute(
        select(Subscription)
        .where(
            Subscription.organization_id == organization_id,
            Subscription.app_id == app_id,
            Subscription.contact_id == contact_id,
        )
        .order_by(Subscription.created_at.desc())
    )

    return list(result.scalars().all())


async def list_app_subscriptions(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    limit: int = 100,
    offset: int = 0,
) -> list[Subscription]:
    result = await db.execute(
        select(Subscription)
        .where(
            Subscription.organization_id == organization_id,
            Subscription.app_id == app_id,
        )
        .order_by(Subscription.created_at.desc(), Subscription.id)
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars().all())


async def get_subscription(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    contact_id: UUID,
    subscription_id: UUID,
) -> Subscription | None:
    result = await db.execute(
        select(Subscription).where(
            Subscription.id == subscription_id,
            Subscription.organization_id == organization_id,
            Subscription.app_id == app_id,
            Subscription.contact_id == contact_id,
        )
    )

    return result.scalar_one_or_none()


async def update_subscription(
    db: AsyncSession,
    subscription: Subscription,
    data: SubscriptionUpdate,
) -> Subscription:
    now = datetime.now(timezone.utc)
    changes = data.model_dump(exclude_unset=True)

    new_status = changes.get("status")

    try:
        if (
            new_status is not None
            and new_status != subscription.status
        ):
            source = changes.get("consent_source")

            if not source or not source.strip():
                raise ValueError(
                    "A consent source is required for consent changes."
                )

            source = source.strip()

            if new_status == "subscribed":
                subscription.consent_at = now
                subscription.unsubscribed_at = None

                await record_consent_history(
                    db,
                    subscription,
                    action="granted",
                    consent_source=source,
                    metadata=changes.get(
                        "subscription_metadata",
                        subscription.subscription_metadata,
                    ),
                )

            else:
                subscription.unsubscribed_at = now

                await record_consent_history(
                    db,
                    subscription,
                    action="withdrawn",
                    consent_source=source,
                    metadata=changes.get(
                        "subscription_metadata",
                        subscription.subscription_metadata,
                    ),
                )

            subscription.status = new_status
            subscription.consent_source = source

        elif "consent_source" in changes:
            subscription.consent_source = changes["consent_source"]

        if "subscription_metadata" in changes:
            subscription.subscription_metadata = (
                changes["subscription_metadata"]
            )

        await db.commit()
        await db.refresh(subscription)

    except Exception:
        await db.rollback()
        raise

    return subscription


async def get_consent_history(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    contact_id: UUID,
    channel: str | None = None,
) -> list[ConsentHistory]:
    query = select(ConsentHistory).where(
        ConsentHistory.organization_id == organization_id,
        ConsentHistory.app_id == app_id,
        ConsentHistory.contact_id == contact_id,
    )

    if channel is not None:
        query = query.where(ConsentHistory.channel == channel)

    result = await db.execute(
        query.order_by(ConsentHistory.created_at.desc())
    )

    return list(result.scalars().all())
