
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event_definition import EventDefinition
from app.schemas.event_definition import (
    EventDefinitionCreate,
    EventDefinitionUpdate,
)


async def create_event_definition(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    user_id: UUID,
    payload: EventDefinitionCreate,
) -> EventDefinition:
    definition = EventDefinition(
        organization_id=organization_id,
        app_id=app_id,
        name=payload.name,
        description=payload.description,
        properties_schema=payload.properties_schema,
        created_by_user_id=user_id,
    )

    db.add(definition)
    await db.commit()
    await db.refresh(definition)

    return definition


async def list_event_definitions(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    definition_status: str | None,
    limit: int,
    offset: int,
) -> list[EventDefinition]:
    query = select(EventDefinition).where(
        EventDefinition.organization_id == organization_id,
        EventDefinition.app_id == app_id,
    )

    if definition_status is not None:
        query = query.where(
            EventDefinition.status == definition_status
        )

    query = (
        query
        .order_by(EventDefinition.created_at.desc())
        .limit(limit)
        .offset(offset)
    )

    result = await db.scalars(query)
    return list(result.all())


async def get_event_definition(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    definition_id: UUID,
) -> EventDefinition | None:
    return await db.scalar(
        select(EventDefinition).where(
            EventDefinition.id == definition_id,
            EventDefinition.organization_id == organization_id,
            EventDefinition.app_id == app_id,
        )
    )


async def update_event_definition(
    db: AsyncSession,
    definition: EventDefinition,
    payload: EventDefinitionUpdate,
) -> EventDefinition:
    update_data = payload.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(definition, field, value)

    await db.commit()
    await db.refresh(definition)

    return definition


async def archive_event_definition(
    db: AsyncSession,
    definition: EventDefinition,
) -> EventDefinition:
    definition.status = "archived"

    await db.commit()
    await db.refresh(definition)

    return definition
