from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.campaign_batch_service import process_campaign_run
from app.core.auth import get_current_user
from app.core.authorization import require_app_access, require_app_permission
from app.db.dependencies import get_db
from app.models.user import User
from app.schemas.campaign_run import CampaignRunResponse
from app.services.campaign_execution_service import create_campaign_run
from app.services.campaign_recipient_service import (
    create_campaign_recipients,
    get_campaign_run_recipients,
)
from app.services.campaign_delivery_service import send_campaign_recipient


router = APIRouter(
    prefix="/campaigns",
    tags=["Campaign Execution"],
)


@router.post(
    "/{campaign_id}/runs",
    response_model=CampaignRunResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_campaign_execution_run(
    campaign_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_permission(
        db,
        organization_id,
        app_id,
        current_user.id,
        "campaign:send",
    )

    try:
        return await create_campaign_run(
            db=db,
            organization_id=organization_id,
            app_id=app_id,
            campaign_id=campaign_id,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error


@router.post(
    "/runs/{campaign_run_id}/recipients",
    status_code=status.HTTP_200_OK,
)
async def populate_campaign_run_recipients(
    campaign_run_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_permission(
        db,
        organization_id,
        app_id,
        current_user.id,
        "campaign:send",
    )

    try:
        created_count = await create_campaign_recipients(
            db=db,
            organization_id=organization_id,
            app_id=app_id,
            campaign_run_id=campaign_run_id,
        )

        return {
            "campaign_run_id": campaign_run_id,
            "created_recipients": created_count,
            "message": "Campaign recipients created successfully.",
        }
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error


@router.get(
    "/runs/{campaign_run_id}/recipients",
)
async def list_campaign_run_recipients(
    campaign_run_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(
        db, organization_id, app_id, current_user.id
    )

    try:
        return await get_campaign_run_recipients(
            db=db,
            organization_id=organization_id,
            app_id=app_id,
            campaign_run_id=campaign_run_id,
            limit=limit,
            offset=offset,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error


@router.post(
    "/runs/{campaign_run_id}/recipients/{recipient_id}/send",
)
async def send_campaign_run_recipient(
    campaign_run_id: UUID,
    recipient_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_permission(
        db,
        organization_id,
        app_id,
        current_user.id,
        "campaign:send",
    )

    try:
        return await send_campaign_recipient(
            db=db,
            organization_id=organization_id,
            app_id=app_id,
            campaign_run_id=campaign_run_id,
            recipient_id=recipient_id,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error


@router.post(
    "/runs/{campaign_run_id}/process",
)
async def process_campaign_execution_run(
    campaign_run_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    batch_size: int = Query(default=100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_permission(
        db,
        organization_id,
        app_id,
        current_user.id,
        "campaign:send",
    )

    try:
        return await process_campaign_run(
            db=db,
            organization_id=organization_id,
            app_id=app_id,
            campaign_run_id=campaign_run_id,
            batch_size=batch_size,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error

