from fastapi import APIRouter, HTTPException, status

from app.core.config import settings


router = APIRouter(prefix="/push", tags=["Web Push"])


@router.get("/vapid-public-key")
async def get_vapid_public_key():
    """Expose the application server key required by browser subscriptions."""
    if not settings.WEB_PUSH_VAPID_PUBLIC_KEY:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Web Push is not configured.",
        )
    return {"public_key": settings.WEB_PUSH_VAPID_PUBLIC_KEY}
