from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.api_key_auth import get_current_api_key
from app.core.rate_limit import limiter
from app.db.dependencies import get_db
from app.models.api_key import ApiKey
from app.schemas.sdk import (
    InAppMessageResponse,
    InAppMessageTrackRequest,
    InAppMessageTrackResponse,
    SDKIdentifyRequest,
    SDKIdentifyResponse,
    WebPushRegistrationRequest,
    WebPushRegistrationResponse,
)
from app.services.in_app_service import (
    get_eligible_in_app_messages,
    identify_sdk_contact,
    track_in_app_message_event,
)
from app.services.sdk_service import register_web_push_subscription


router = APIRouter(prefix="/sdk", tags=["SDK"])


@router.post(
    "/identify",
    response_model=SDKIdentifyResponse,
)
@limiter.limit("60/minute")
async def identify_sdk_contact_endpoint(
    request: Request,
    payload: SDKIdentifyRequest,
    api_key: ApiKey = Depends(get_current_api_key),
    db: AsyncSession = Depends(get_db),
):
    if api_key.key_type != "public":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="A public app API key is required for SDK identification.",
        )
    try:
        contact = await identify_sdk_contact(db, api_key, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return {"contact_id": contact.id, "external_id": contact.external_id}


@router.get(
    "/in-app/messages",
    response_model=list[InAppMessageResponse],
)
@limiter.limit("120/minute")
async def get_sdk_in_app_messages_endpoint(
    request: Request,
    external_id: str = Query(min_length=8, max_length=255),
    api_key: ApiKey = Depends(get_current_api_key),
    db: AsyncSession = Depends(get_db),
):
    if api_key.key_type != "public":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="A public app API key is required for SDK messages.",
        )
    messages = await get_eligible_in_app_messages(db, api_key, external_id)
    return messages


@router.post(
    "/in-app/impressions",
    response_model=InAppMessageTrackResponse,
)
@limiter.limit("120/minute")
async def track_sdk_in_app_impression_endpoint(
    request: Request,
    payload: InAppMessageTrackRequest,
    api_key: ApiKey = Depends(get_current_api_key),
    db: AsyncSession = Depends(get_db),
):
    return await _track_in_app_event(db, api_key, payload, "impression")


@router.post(
    "/in-app/clicks",
    response_model=InAppMessageTrackResponse,
)
@limiter.limit("120/minute")
async def track_sdk_in_app_click_endpoint(
    request: Request,
    payload: InAppMessageTrackRequest,
    api_key: ApiKey = Depends(get_current_api_key),
    db: AsyncSession = Depends(get_db),
):
    return await _track_in_app_event(db, api_key, payload, "click")


async def _track_in_app_event(
    db: AsyncSession,
    api_key: ApiKey,
    payload: InAppMessageTrackRequest,
    event_type: str,
) -> dict[str, str]:
    if api_key.key_type != "public":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="A public app API key is required for SDK tracking.",
        )
    try:
        await track_in_app_message_event(
            db,
            api_key,
            payload.external_id,
            payload.campaign_id,
            event_type,
            payload.idempotency_key,
            payload.properties,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return {"message": f"In-app message {event_type} recorded."}


@router.post(
    "/subscriptions/register",
    response_model=WebPushRegistrationResponse,
    status_code=status.HTTP_200_OK,
)
@limiter.limit("20/minute")
async def register_web_push_subscription_endpoint(
    request: Request,
    payload: WebPushRegistrationRequest,
    api_key: ApiKey = Depends(get_current_api_key),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await register_web_push_subscription(db, api_key, payload)
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A contact or browser subscription with these values already exists.",
        ) from exc
    except ValueError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Web Push subscription storage is not configured.",
        ) from exc
