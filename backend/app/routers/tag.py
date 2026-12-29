from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.authorization import require_app_access
from app.db.dependencies import get_db
from app.models.user import User
from app.schemas.tag import (
    ContactTagResponse,
    TagCreate,
    TagResponse,
    TagUpdate,
)
from app.services.tag_service import (
    attach_tag_to_contact,
    create_tag,
    delete_tag,
    get_active_contact,
    get_tag,
    list_contact_tags,
    list_tags,
    remove_tag_from_contact,
    update_tag,
)


router = APIRouter(prefix="/tags", tags=["Tags"])

contact_tag_router = APIRouter(
    prefix="/contacts/{contact_id}/tags",
    tags=["Contact Tags"],
)


async def verify_app_access(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    current_user: User,
) -> None:
    await require_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )


async def verify_active_contact(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    contact_id: UUID,
) -> None:
    contact = await get_active_contact(
        db,
        organization_id,
        app_id,
        contact_id,
    )

    if contact is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active contact not found.",
        )


@router.post(
    "",
    response_model=TagResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_tag_endpoint(
    data: TagCreate,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_app_access(db, organization_id, app_id, current_user)

    try:
        return await create_tag(db, organization_id, app_id, data)
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A tag with this name already exists in this app.",
        ) from exc


@router.get("", response_model=list[TagResponse])
async def list_tags_endpoint(
    organization_id: UUID,
    app_id: UUID,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_app_access(db, organization_id, app_id, current_user)

    return await list_tags(
        db,
        organization_id,
        app_id,
        skip,
        limit,
    )


@router.get("/{tag_id}", response_model=TagResponse)
async def get_tag_endpoint(
    tag_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_app_access(db, organization_id, app_id, current_user)

    tag = await get_tag(db, organization_id, app_id, tag_id)

    if tag is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tag not found.",
        )

    return tag


@router.patch("/{tag_id}", response_model=TagResponse)
async def update_tag_endpoint(
    tag_id: UUID,
    data: TagUpdate,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_app_access(db, organization_id, app_id, current_user)

    tag = await get_tag(db, organization_id, app_id, tag_id)

    if tag is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tag not found.",
        )

    try:
        return await update_tag(db, tag, data)
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A tag with this name already exists in this app.",
        ) from exc


@router.delete("/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tag_endpoint(
    tag_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_app_access(db, organization_id, app_id, current_user)

    tag = await get_tag(db, organization_id, app_id, tag_id)

    if tag is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tag not found.",
        )

    try:
        await delete_tag(db, tag)
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This tag is assigned to contacts and cannot be deleted.",
        ) from exc


@contact_tag_router.get("", response_model=list[TagResponse])
async def list_contact_tags_endpoint(
    contact_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_app_access(db, organization_id, app_id, current_user)
    await verify_active_contact(db, organization_id, app_id, contact_id)

    return await list_contact_tags(
        db,
        organization_id,
        app_id,
        contact_id,
    )


@contact_tag_router.post(
    "/{tag_id}",
    response_model=ContactTagResponse,
    status_code=status.HTTP_201_CREATED,
)
async def attach_tag_endpoint(
    contact_id: UUID,
    tag_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_app_access(db, organization_id, app_id, current_user)
    await verify_active_contact(db, organization_id, app_id, contact_id)

    tag = await get_tag(db, organization_id, app_id, tag_id)

    if tag is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tag not found.",
        )

    try:
        return await attach_tag_to_contact(
            db,
            organization_id,
            app_id,
            contact_id,
            tag_id,
        )
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This tag is already assigned to the contact.",
        ) from exc


@contact_tag_router.delete(
    "/{tag_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_tag_endpoint(
    contact_id: UUID,
    tag_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_app_access(db, organization_id, app_id, current_user)
    await verify_active_contact(db, organization_id, app_id, contact_id)

    tag = await get_tag(db, organization_id, app_id, tag_id)

    if tag is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tag not found.",
        )

    removed = await remove_tag_from_contact(
        db,
        organization_id,
        app_id,
        contact_id,
        tag_id,
    )

    if not removed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="This tag is not assigned to the contact.",
        )