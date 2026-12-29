from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.db.dependencies import get_db
from app.routers.organization_member import get_actor_membership
from app.schemas.app import (
    AppCreate,
    AppResponse,
    AppUpdate,
    AppStatusUpdate,
)
from app.services.app_service import (
    create_app,
    get_apps,
    get_app_by_id,
    update_app,
    change_app_status,
)


router = APIRouter(
    prefix="/apps",
    tags=["App Management"],
)


def require_owner_or_admin(membership):
    if membership.role not in {"owner", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only organization owners and admins can manage apps.",
        )


def raise_app_error(error: ValueError):
    if str(error) == "App not found.":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        )

    raise HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        detail=str(error),
    )


@router.post(
    "",
    response_model=AppResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_new_app(
    data: AppCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    membership = await get_actor_membership(
        db=db,
        organization_id=data.organization_id,
        user_id=current_user.id,
    )

    require_owner_or_admin(membership)

    try:
        return await create_app(
            db=db,
            data=data,
            created_by_user_id=current_user.id,
        )
    except ValueError as error:
        raise_app_error(error)


@router.get(
    "",
    response_model=list[AppResponse],
)
async def list_apps(
    organization_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    await get_actor_membership(
        db=db,
        organization_id=organization_id,
        user_id=current_user.id,
    )

    return await get_apps(
        db=db,
        organization_id=organization_id,
    )


@router.get(
    "/{app_id}",
    response_model=AppResponse,
)
async def retrieve_app(
    app_id: UUID,
    organization_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    await get_actor_membership(
        db=db,
        organization_id=organization_id,
        user_id=current_user.id,
    )

    app = await get_app_by_id(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
    )

    if app is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="App not found.",
        )

    return app


@router.patch(
    "/{app_id}",
    response_model=AppResponse,
)
async def update_existing_app(
    app_id: UUID,
    organization_id: UUID,
    data: AppUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    membership = await get_actor_membership(
        db=db,
        organization_id=organization_id,
        user_id=current_user.id,
    )

    require_owner_or_admin(membership)

    try:
        return await update_app(
            db=db,
            organization_id=organization_id,
            app_id=app_id,
            data=data,
        )
    except ValueError as error:
        raise_app_error(error)


@router.patch(
    "/{app_id}/status",
    response_model=AppResponse,
)
async def update_existing_app_status(
    app_id: UUID,
    organization_id: UUID,
    data: AppStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    membership = await get_actor_membership(
        db=db,
        organization_id=organization_id,
        user_id=current_user.id,
    )

    require_owner_or_admin(membership)

    try:
        return await change_app_status(
            db=db,
            organization_id=organization_id,
            app_id=app_id,
            new_status=data.status,
        )
    except ValueError as error:
        raise_app_error(error)
