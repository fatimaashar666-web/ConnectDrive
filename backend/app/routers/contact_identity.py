
from uuid import UUID
from app.core.config import settings
from app.services.contact_identity_service import (
    verify_contact_identity_for_testing,
)
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.authorization import require_app_access
from app.db.dependencies import get_db
from app.models.user import User
from app.schemas.contact_identity import (
    ContactIdentityCreate,
    ContactIdentityResponse,
    ContactIdentityVerificationRequest,
)
from app.services.contact_identity_service import (
    create_contact_identity,
    delete_contact_identity,
    get_active_contact,
    get_contact_identity,
    list_contact_identities,
    set_primary_contact_identity,
)
from app.services.contact_identity_verification_service import (
    send_contact_identity_verification,
    verify_contact_identity_email,
)


router = APIRouter(
    prefix="/contacts/{contact_id}/identities",
    tags=["Contact Identities"],
)

verification_router = APIRouter(
    prefix="/contact-identities",
    tags=["Contact Identity Verification"],
)


@verification_router.post("/verify-email")
async def verify_contact_email_endpoint(
    payload: ContactIdentityVerificationRequest,
    db: AsyncSession = Depends(get_db),
):
    try:
        verified = await verify_contact_identity_email(db, payload.token)
    except Exception as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to verify this email address. Please try again.",
        ) from exc

    if not verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This verification link is invalid, expired, or already used.",
        )
    return {"message": "Email address verified successfully."}


async def authorize_contact(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    contact_id: UUID,
    user_id: UUID,
):
    await require_app_access(
        db,
        organization_id,
        app_id,
        user_id,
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
    response_model=ContactIdentityResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_identity_endpoint(
    contact_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    payload: ContactIdentityCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await authorize_contact(
        db,
        organization_id,
        app_id,
        contact_id,
        current_user.id,
    )

    try:
        return await create_contact_identity(
            db,
            organization_id,
            app_id,
            contact_id,
            payload,
        )
    except ValueError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This identifier already exists for this channel in the app.",
        ) from exc


@router.post("/{identity_id}/send-verification")
async def send_contact_email_verification_endpoint(
    contact_id: UUID,
    identity_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await authorize_contact(db, organization_id, app_id, contact_id, current_user.id)
    identity = await get_contact_identity(
        db,
        organization_id,
        app_id,
        contact_id,
        identity_id,
    )
    if identity is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contact identity not found.")
    try:
        await send_contact_identity_verification(db, identity)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Email service is temporarily unavailable. Please try again later.",
        ) from exc
    return {"message": "Verification email sent successfully."}


@router.get(
    "",
    response_model=list[ContactIdentityResponse],
)
async def list_identities_endpoint(
    contact_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await authorize_contact(
        db,
        organization_id,
        app_id,
        contact_id,
        current_user.id,
    )

    return await list_contact_identities(
        db,
        organization_id,
        app_id,
        contact_id,
    )


@router.patch(
    "/{identity_id}/primary",
    response_model=ContactIdentityResponse,
)
async def set_primary_identity_endpoint(
    contact_id: UUID,
    identity_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await authorize_contact(
        db,
        organization_id,
        app_id,
        contact_id,
        current_user.id,
    )

    identity = await get_contact_identity(
        db,
        organization_id,
        app_id,
        contact_id,
        identity_id,
    )

    if identity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contact identity not found.",
        )

    try:
        return await set_primary_contact_identity(db, identity)
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Could not set this identity as primary.",
        ) from exc


@router.patch(
    "/{identity_id}/verify-test",
    response_model=ContactIdentityResponse,
)
async def verify_identity_for_testing_endpoint(
    contact_id: UUID,
    identity_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not settings.ALLOW_TEST_IDENTITY_VERIFICATION:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Endpoint not available.",
        )

    await authorize_contact(
        db,
        organization_id,
        app_id,
        contact_id,
        current_user.id,
    )

    identity = await get_contact_identity(
        db,
        organization_id,
        app_id,
        contact_id,
        identity_id,
    )

    if identity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contact identity not found.",
        )

    try:
        return await verify_contact_identity_for_testing(
            db,
            identity,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

@router.delete(
    "/{identity_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_identity_endpoint(
    contact_id: UUID,
    identity_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await authorize_contact(
        db,
        organization_id,
        app_id,
        contact_id,
        current_user.id,
    )

    identity = await get_contact_identity(
        db,
        organization_id,
        app_id,
        contact_id,
        identity_id,
    )

    if identity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contact identity not found.",
        )

    await delete_contact_identity(db, identity)

