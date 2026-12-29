
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.authorization import require_app_access
from app.db.dependencies import get_db
from app.models.user import User
from app.schemas.subscription import (
    SubscriptionCreate,
    SubscriptionResponse,
    SubscriptionUpdate,
    ConsentHistoryResponse,
)
from app.services.subscription_service import (
    create_subscription,
    get_active_contact,
    get_subscription,
    list_app_subscriptions,
    list_subscriptions,
    update_subscription,
    get_consent_history
)


app_subscription_router = APIRouter(
    prefix="/subscriptions",
    tags=["Subscriptions"],
)


@app_subscription_router.get(
    "",
    response_model=list[SubscriptionResponse],
)
async def list_app_subscriptions_endpoint(
    organization_id: UUID,
    app_id: UUID,
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(db, organization_id, app_id, current_user.id)
    return await list_app_subscriptions(
        db,
        organization_id,
        app_id,
        limit=limit,
        offset=offset,
    )


router = APIRouter(
    prefix="/contacts/{contact_id}/subscriptions",
    tags=["Contact Subscriptions"],
)


async def verify_access(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    contact_id: UUID,
    current_user: User,
) -> None:
    await require_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )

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
    response_model=SubscriptionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_subscription_endpoint(
    contact_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    data: SubscriptionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_access(
        db, organization_id, app_id, contact_id, current_user
    )

    try:
        return await create_subscription(
            db,
            organization_id,
            app_id,
            contact_id,
            data,
        )
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A subscription for this contact and channel already exists.",
        ) from exc


@router.get(
    "",
    response_model=list[SubscriptionResponse],
)
async def list_subscriptions_endpoint(
    contact_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_access(
        db, organization_id, app_id, contact_id, current_user
    )

    return await list_subscriptions(
        db,
        organization_id,
        app_id,
        contact_id,
    )

@router.get(
    "/consent-history",
    response_model=list[ConsentHistoryResponse],
)
async def get_consent_history_endpoint(
    contact_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    channel: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_access(
        db, organization_id, app_id, contact_id, current_user
    )

    return await get_consent_history(
        db,
        organization_id,
        app_id,
        contact_id,
        channel,
    )

@router.get(
    "/{subscription_id}",
    response_model=SubscriptionResponse,
)
async def get_subscription_endpoint(
    contact_id: UUID,
    subscription_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_access(
        db, organization_id, app_id, contact_id, current_user
    )

    subscription = await get_subscription(
        db,
        organization_id,
        app_id,
        contact_id,
        subscription_id,
    )

    if subscription is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subscription not found.",
        )

    return subscription


@router.patch(
    "/{subscription_id}",
    response_model=SubscriptionResponse,
)
async def update_subscription_endpoint(
    contact_id: UUID,
    subscription_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    data: SubscriptionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_access(
        db, organization_id, app_id, contact_id, current_user
    )

    subscription = await get_subscription(
        db,
        organization_id,
        app_id,
        contact_id,
        subscription_id,
    )

    if subscription is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subscription not found.",
        )

    if (
        data.status == "subscribed"
        and subscription.status != "subscribed"
        and not (
            data.consent_source
            or subscription.consent_source
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="A consent source is required when subscribing.",
        )
    return await update_subscription(db, subscription, data)



