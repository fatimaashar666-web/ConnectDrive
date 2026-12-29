
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.authorization import require_app_access
from app.db.dependencies import get_db
from app.models.user import User
from app.schemas.event_definition import (
    EventDefinitionCreate,
    EventDefinitionResponse,
    EventDefinitionUpdate,
)
from app.services.event_definition_service import (
    archive_event_definition,
    create_event_definition,
    get_event_definition,
    list_event_definitions,
    update_event_definition,
)


router = APIRouter(
    prefix="/event-definitions",
    tags=["Event Definitions"],
)


async def verify_app_access(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    current_user: User,
):
    await require_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )


async def get_definition_or_404(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    definition_id: UUID,
):
    definition = await get_event_definition(
        db,
        organization_id,
        app_id,
        definition_id,
    )

    if definition is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event definition not found.",
        )

    return definition


@router.post(
    "",
    response_model=EventDefinitionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_event_definition_endpoint(
    organization_id: UUID,
    app_id: UUID,
    payload: EventDefinitionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_app_access(
        db, organization_id, app_id, current_user
    )

    try:
        return await create_event_definition(
            db,
            organization_id,
            app_id,
            current_user.id,
            payload,
        )
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An event definition with this name already exists.",
        ) from exc


@router.get(
    "",
    response_model=list[EventDefinitionResponse],
)
async def list_event_definitions_endpoint(
    organization_id: UUID,
    app_id: UUID,
    definition_status: Literal["active", "archived"] | None = Query(
        default="active",
        alias="status",
    ),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_app_access(
        db, organization_id, app_id, current_user
    )

    return await list_event_definitions(
        db,
        organization_id,
        app_id,
        definition_status,
        limit,
        offset,
    )


@router.get(
    "/{definition_id}",
    response_model=EventDefinitionResponse,
)
async def get_event_definition_endpoint(
    definition_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_app_access(
        db, organization_id, app_id, current_user
    )

    return await get_definition_or_404(
        db,
        organization_id,
        app_id,
        definition_id,
    )


@router.patch(
    "/{definition_id}",
    response_model=EventDefinitionResponse,
)
async def update_event_definition_endpoint(
    definition_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    payload: EventDefinitionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_app_access(
        db, organization_id, app_id, current_user
    )

    definition = await get_definition_or_404(
        db,
        organization_id,
        app_id,
        definition_id,
    )

    if definition.status == "archived":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Archived event definitions cannot be updated.",
        )

    try:
        return await update_event_definition(
            db,
            definition,
            payload,
        )
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An event definition with this name already exists.",
        ) from exc


@router.post(
    "/{definition_id}/archive",
    response_model=EventDefinitionResponse,
)
async def archive_event_definition_endpoint(
    definition_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_app_access(
        db, organization_id, app_id, current_user
    )

    definition = await get_definition_or_404(
        db,
        organization_id,
        app_id,
        definition_id,
    )

    if definition.status == "archived":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Event definition is already archived.",
        )

    return await archive_event_definition(db, definition)
