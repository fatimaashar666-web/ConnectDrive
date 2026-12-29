from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.core.auth import get_current_user
from app.db.dependencies import get_db
from app.schemas.user import UserResponse, UserUpdate
from app.services.user_service import (
    get_user_by_id,
    update_user_profile
)

from app.services.email_verification_service import send_verification_email

router = APIRouter(
    prefix="/users",
    tags=["User Management"],
)


@router.get(
    "/profile",
    response_model=UserResponse,
)
async def get_profile(
    current_user:User =Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await get_user_by_id(
        db=db,
        user_id=current_user.id,
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    return user


@router.patch(
    "/me",
    response_model=UserResponse,
)
async def update_my_profile(
    data: UserUpdate,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await update_user_profile(
        db=db,
        user_id=current_user.id,
        data=data,
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    return user




@router.post("/me/send-verification")
async def send_my_verification_email(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await get_user_by_id(
        db=db,
        user_id=current_user.id,
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    if user.is_email_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Your email address is already verified.",
        )  

    try:
        await send_verification_email(
            db=db,
            user=user,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    except RuntimeError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Email service is temporarily unavailable. Please try again later.",
        )

    return {
        "message": "Verification email sent successfully."
    }


