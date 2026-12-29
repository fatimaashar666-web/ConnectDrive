import uuid
from app.schemas.campaign_analytics import CampaignAnalyticsResponse
from app.services.campaign_analytics_service import get_campaign_analytics
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.authorization import require_app_permission
from app.db.dependencies import get_db
from app.models.user import User
from app.schemas.campaign import (
    CampaignCreate,
    CampaignResponse,
    CampaignUpdate,
)
from app.services import campaign_service


router = APIRouter(
    prefix="/campaigns",
    tags=["Campaigns"],
)


async def authorize_campaign_access(
    db: AsyncSession,
    organization_id: uuid.UUID,
    app_id: uuid.UUID,
    current_user: User,
    permission: str,
) -> None:
    await require_app_permission(
        db,
        organization_id,
        app_id,
        current_user.id,
        permission,
    )


@router.post(
    "",
    response_model=CampaignResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_campaign(
    organization_id: uuid.UUID,
    app_id: uuid.UUID,
    campaign_data: CampaignCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await authorize_campaign_access(
        db, organization_id, app_id, current_user, "campaign:create"
    )

    try:
        return await campaign_service.create_campaign(
            db=db,
            organization_id=organization_id,
            app_id=app_id,
            campaign_data=campaign_data,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error
    except IntegrityError as error:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Campaign name already exists, or the organization, "
                "app, template or segment reference is invalid."
            ),
        ) from error


@router.get(
    "",
    response_model=list[CampaignResponse],
)
async def list_campaigns(
    organization_id: uuid.UUID,
    app_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await authorize_campaign_access(
        db, organization_id, app_id, current_user, "campaign:read"
    )

    return await campaign_service.get_campaigns(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
    )


@router.get(
    "/{campaign_id}",
    response_model=CampaignResponse,
)
async def get_campaign(
    campaign_id: uuid.UUID,
    organization_id: uuid.UUID,
    app_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await authorize_campaign_access(
        db, organization_id, app_id, current_user, "campaign:read"
    )

    campaign = await campaign_service.get_campaign_by_id(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
        campaign_id=campaign_id,
    )

    if campaign is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Campaign not found.",
        )

    return campaign


@router.patch(
    "/{campaign_id}",
    response_model=CampaignResponse,
)
async def update_campaign(
    campaign_id: uuid.UUID,
    organization_id: uuid.UUID,
    app_id: uuid.UUID,
    campaign_data: CampaignUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await authorize_campaign_access(
        db, organization_id, app_id, current_user, "campaign:update"
    )

    campaign = await campaign_service.get_campaign_by_id(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
        campaign_id=campaign_id,
    )

    if campaign is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Campaign not found.",
        )

    try:
        return await campaign_service.update_campaign(
            db=db,
            campaign=campaign,
            campaign_data=campaign_data,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error
    except IntegrityError as error:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Campaign name already exists, or a referenced "
                "template or segment is invalid."
            ),
        ) from error

    
@router.get(
    "/{campaign_id}/analytics",
    response_model=CampaignAnalyticsResponse,
)
async def get_campaign_analytics_endpoint(
    campaign_id: uuid.UUID,
    organization_id: uuid.UUID,
    app_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_permission(
        db,
        organization_id,
        app_id,
        current_user.id,
        "campaign:read",
    )

    analytics = await get_campaign_analytics(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
        campaign_id=campaign_id,
    )

    if analytics is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Campaign not found.",
        )

    return analytics

@router.delete(
    "/{campaign_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_campaign(
    campaign_id: uuid.UUID,
    organization_id: uuid.UUID,
    app_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await authorize_campaign_access(
        db, organization_id, app_id, current_user, "campaign:update"
    )

    campaign = await campaign_service.get_campaign_by_id(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
        campaign_id=campaign_id,
    )

    if campaign is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Campaign not found.",
        )

    await campaign_service.delete_campaign(
        db=db,
        campaign=campaign,
    )
