import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.authorization import require_app_access
from app.db.dependencies import get_db
from app.models.user import User
from app.schemas.template import (
    TemplateCreate,
    TemplateResponse,
    TemplateUpdate,
)
from app.services import template_service


router = APIRouter(
    prefix="/templates",
    tags=["Templates"],
)


async def authorize_template_access(
    db: AsyncSession,
    organization_id: uuid.UUID,
    app_id: uuid.UUID,
    current_user: User,
) -> None:
    await require_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )


@router.post(
    "",
    response_model=TemplateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_template(
    organization_id: uuid.UUID,
    app_id: uuid.UUID,
    template_data: TemplateCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await authorize_template_access(
        db, organization_id, app_id, current_user
    )

    try:
        return await template_service.create_template(
            db=db,
            organization_id=organization_id,
            app_id=app_id,
            template_data=template_data,
        )
    except IntegrityError as error:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Template name already exists or the organization/app is invalid.",
        ) from error


@router.get(
    "",
    response_model=list[TemplateResponse],
)
async def list_templates(
    organization_id: uuid.UUID,
    app_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await authorize_template_access(
        db, organization_id, app_id, current_user
    )

    return await template_service.get_templates(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
    )


@router.get(
    "/{template_id}",
    response_model=TemplateResponse,
)
async def get_template(
    template_id: uuid.UUID,
    organization_id: uuid.UUID,
    app_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await authorize_template_access(
        db, organization_id, app_id, current_user
    )

    template = await template_service.get_template_by_id(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
        template_id=template_id,
    )

    if template is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found.",
        )

    return template


@router.patch(
    "/{template_id}",
    response_model=TemplateResponse,
)
async def update_template(
    template_id: uuid.UUID,
    organization_id: uuid.UUID,
    app_id: uuid.UUID,
    template_data: TemplateUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await authorize_template_access(
        db, organization_id, app_id, current_user
    )

    template = await template_service.get_template_by_id(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
        template_id=template_id,
    )

    if template is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found.",
        )

    try:
        return await template_service.update_template(
            db=db,
            template=template,
            template_data=template_data,
        )
    except IntegrityError as error:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Template name already exists.",
        ) from error


@router.delete(
    "/{template_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_template(
    template_id: uuid.UUID,
    organization_id: uuid.UUID,
    app_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await authorize_template_access(
        db, organization_id, app_id, current_user
    )

    template = await template_service.get_template_by_id(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
        template_id=template_id,
    )

    if template is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found.",
        )

    await template_service.delete_template(
        db=db,
        template=template,
    )
