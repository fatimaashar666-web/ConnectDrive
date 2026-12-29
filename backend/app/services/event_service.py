from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timezone
from app.models.api_key import ApiKey
from app.models.contact import Contact
from app.models.event import Event
from app.models.event_definition import EventDefinition
from app.schemas.event import EventCreate, EventListFilters


async def get_active_event_contact(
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


async def get_active_event_definition(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    event_definition_id: UUID,
) -> EventDefinition | None:
    return await db.scalar(
        select(EventDefinition).where(
            EventDefinition.id == event_definition_id,
            EventDefinition.organization_id == organization_id,
            EventDefinition.app_id == app_id,
            EventDefinition.status == "active",
        )
    )


async def create_event(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    payload: EventCreate,
) -> Event:
    event = Event(
        organization_id=organization_id,
        app_id=app_id,
        contact_id=payload.contact_id,
        event_definition_id=payload.event_definition_id,
        name=payload.name,
        properties=payload.properties,
        source=payload.source,
        idempotency_key=payload.idempotency_key,
        occurred_at=payload.occurred_at,
    )

    db.add(event)
    await db.commit()
    await db.refresh(event)

    return event


async def list_events(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    filters: EventListFilters,
    limit: int,
    offset: int,
) -> list[Event]:
    query = select(Event).where(
        Event.organization_id == organization_id,
        Event.app_id == app_id,
    )

    if filters.contact_id is not None:
        query = query.where(Event.contact_id == filters.contact_id)

    if filters.event_definition_id is not None:
        query = query.where(
            Event.event_definition_id == filters.event_definition_id
        )

    if filters.name is not None:
        query = query.where(Event.name == filters.name)

    if filters.occurred_after is not None:
        query = query.where(
            Event.occurred_at >= filters.occurred_after
        )

    if filters.occurred_before is not None:
        query = query.where(
            Event.occurred_at <= filters.occurred_before
        )

    query = (
        query
        .order_by(Event.occurred_at.desc())
        .limit(limit)
        .offset(offset)
    )

    result = await db.scalars(query)
    return list(result.all())


async def get_event(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    event_id: UUID,
) -> Event | None:
    return await db.scalar(
        select(Event).where(
            Event.id == event_id,
            Event.organization_id == organization_id,
            Event.app_id == app_id,
        )
    )

async def ingest_event(
    db: AsyncSession,
    api_key: ApiKey,
    payload: EventCreate,
) -> Event:
    event = Event(
        organization_id=api_key.organization_id,
        app_id=api_key.app_id,
        contact_id=payload.contact_id,
        event_definition_id=payload.event_definition_id,
        name=payload.name,
        properties=payload.properties,
        source="sdk" if api_key.key_type == "public" else "api",
        idempotency_key=payload.idempotency_key,
        occurred_at=payload.occurred_at,
    )

    api_key.last_used_at = datetime.now(timezone.utc)

    db.add(event)

    try:
        await db.commit()
        await db.refresh(event)
    except Exception:
        await db.rollback()
        raise

    return event
