from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.api_key_auth import get_current_api_key
from app.core.auth import get_current_user
from app.core.authorization import require_app_access
from app.db.dependencies import get_db
from app.models.api_key import ApiKey
from app.models.contact import Contact
from app.models.user import User
from app.schemas.event import EventCreate, EventListFilters, EventResponse
from app.services.event_service import (
    create_event,
    get_active_event_contact,
    get_active_event_definition,
    get_event,
    ingest_event,
    list_events,
)
from app.schemas.event_analytics import EventAnalyticsResponse
from app.services.event_analytics_service import get_event_analytics

router = APIRouter(
    prefix="/events",
    tags=["Events"],
)


@router.post(
    "",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_event_endpoint(
    organization_id: UUID,
    app_id: UUID,
    payload: EventCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(
        db, organization_id, app_id, current_user.id
    )

    if payload.contact_id is not None:
        contact = await get_active_event_contact(
            db, organization_id, app_id, payload.contact_id
        )
        if contact is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Active contact not found in this app.",
            )

    if payload.event_definition_id is not None:
        definition = await get_active_event_definition(
            db, organization_id, app_id, payload.event_definition_id
        )
        if definition is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Active event definition not found in this app.",
            )

    try:
        return await create_event(
            db, organization_id, app_id, payload
        )
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An event with this idempotency key already exists, or the event references are invalid.",
        ) from exc


@router.get(
    "",
    response_model=list[EventResponse],
)
async def list_events_endpoint(
    organization_id: UUID,
    app_id: UUID,
    contact_id: UUID | None = Query(default=None),
    event_definition_id: UUID | None = Query(default=None),
    name: str | None = Query(default=None, min_length=1, max_length=150),
    occurred_after: datetime | None = Query(default=None),
    occurred_before: datetime | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(
        db, organization_id, app_id, current_user.id
    )

    try:
        filters = EventListFilters(
            contact_id=contact_id,
            event_definition_id=event_definition_id,
            name=name,
            occurred_after=occurred_after,
            occurred_before=occurred_before,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    events = await list_events(
        db, organization_id, app_id, filters, limit, offset
    )

    contact_ids = {event.contact_id for event in events if event.contact_id is not None}
    contact_names: dict[UUID, str] = {}
    if contact_ids:
        contacts = await db.execute(
            select(Contact.id, Contact.full_name, Contact.first_name, Contact.last_name)
            .where(
                Contact.organization_id == organization_id,
                Contact.app_id == app_id,
                Contact.id.in_(contact_ids),
            )
        )
        for contact_id, full_name, first_name, last_name in contacts.all():
            display_name = full_name or " ".join(
                part for part in (first_name, last_name) if part
            )
            if display_name:
                contact_names[contact_id] = display_name

    return [
        EventResponse.model_validate(event).model_copy(
            update={"contact_full_name": contact_names.get(event.contact_id)}
        )
        for event in events
    ]



@router.get(
    "/analytics",
    response_model=EventAnalyticsResponse,
)
async def get_event_analytics_endpoint(
    organization_id: UUID,
    app_id: UUID,
    occurred_after: datetime | None = Query(default=None),
    occurred_before: datetime | None = Query(default=None),
    contact_id: UUID | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(
        db, organization_id, app_id, current_user.id
    )

    for field_name, value in (
        ("occurred_after", occurred_after),
        ("occurred_before", occurred_before),
    ):
        if value is not None and (
            value.tzinfo is None or value.utcoffset() is None
        ):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=f"{field_name} must include a timezone.",
            )

    if (
        occurred_after is not None
        and occurred_before is not None
        and occurred_after > occurred_before
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="occurred_after must be earlier than or equal to occurred_before.",
        )

    return await get_event_analytics(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
        occurred_after=occurred_after,
        occurred_before=occurred_before,
        contact_id=contact_id,
    )

@router.get(
    "/{event_id}",
    response_model=EventResponse,
)
async def get_event_endpoint(
    event_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(
        db, organization_id, app_id, current_user.id
    )

    event = await get_event(
        db, organization_id, app_id, event_id
    )

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found.",
        )

    return event


@router.post(
    "/ingest",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
)
async def ingest_event_endpoint(
    payload: EventCreate,
    db: AsyncSession = Depends(get_db),
    api_key: ApiKey = Depends(get_current_api_key),
):
    if payload.contact_id is not None:
        contact = await get_active_event_contact(
            db,
            api_key.organization_id,
            api_key.app_id,
            payload.contact_id,
        )
        if contact is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Active contact not found in this app.",
            )

    if payload.event_definition_id is not None:
        definition = await get_active_event_definition(
            db,
            api_key.organization_id,
            api_key.app_id,
            payload.event_definition_id,
        )
        if definition is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Active event definition not found in this app.",
            )

    try:
        return await ingest_event(db, api_key, payload)
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An event with this idempotency key already exists, or the event references are invalid.",
        ) from exc
