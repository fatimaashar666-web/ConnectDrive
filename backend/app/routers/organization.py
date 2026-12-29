from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.core.auth import get_current_user
from app.db.dependencies import get_db

from app.models.user import User
from app.models.organization import Organization

from app.schemas.organization import (
    OrganizationCreate,
    OrganizationUpdate,
    OrganizationResponse,
)

from app.services.organization_service import (
    create_organization,
    get_user_organizations,
    get_organization_membership,
    update_organization,
    change_organization_status,
)


router = APIRouter(
    prefix="/organizations",
    tags=["Organization Management"],
)


def organization_response(
    organization: Organization,
    role: str,
) -> dict:
    return {
        "id": str(organization.id),
        "name": organization.name,
        "slug": organization.slug,
        "created_by_user_id": str(organization.created_by_user_id),
        "status": organization.status,
        "role": role,
        "created_at": organization.created_at,
        "updated_at": organization.updated_at,
    }


async def require_organization_membership(
    organization_id: UUID,
    current_user: User,
    db: AsyncSession,
):
    result = await get_organization_membership(
        db=db,
        organization_id=organization_id,
        user_id=current_user.id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found.",
        )

    organization, membership = result

    return organization, membership


def require_owner_or_admin(role: str):
    if role not in ("owner", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to perform this action.",
        )


# --------------------------------------------------
# CREATE ORGANIZATION
# --------------------------------------------------

@router.post(
    "",
    response_model=OrganizationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_organization_endpoint(
    data: OrganizationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        organization = await create_organization(
            db=db,
            user=current_user,
            name=data.name,
            slug=data.slug,
        )

    except IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An organization with this slug already exists.",
        )

    return organization_response(
        organization,
        role="owner",
    )


# --------------------------------------------------
# LIST MY ORGANIZATIONS
# --------------------------------------------------

@router.get(
    "",
    response_model=list[OrganizationResponse],
)
async def list_organizations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    organizations = await get_user_organizations(
        db=db,
        user_id=current_user.id,
    )

    return [
        organization_response(organization, role)
        for organization, role in organizations
    ]


# --------------------------------------------------
# GET ORGANIZATION DETAILS
# --------------------------------------------------

@router.get(
    "/{organization_id}",
    response_model=OrganizationResponse,
)
async def get_organization(
    organization_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    organization, membership = await require_organization_membership(
        organization_id,
        current_user,
        db,
    )

    return organization_response(
        organization,
        membership.role,
    )


# --------------------------------------------------
# UPDATE ORGANIZATION
# --------------------------------------------------

@router.patch(
    "/{organization_id}",
    response_model=OrganizationResponse,
)
async def update_organization_endpoint(
    organization_id: UUID,
    data: OrganizationUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    organization, membership = await require_organization_membership(
        organization_id,
        current_user,
        db,
    )

    require_owner_or_admin(membership.role)

    update_data = data.model_dump(exclude_unset=True)

    if not update_data or all(value is None for value in update_data.values()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one valid field must be provided.",
        )

    try:
        organization = await update_organization(
            db=db,
            organization=organization,
            data=update_data,
        )

    except IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An organization with this slug already exists.",
        )

    return organization_response(
        organization,
        membership.role,
    )


# --------------------------------------------------
# SUSPEND ORGANIZATION
# --------------------------------------------------

@router.post(
    "/{organization_id}/suspend",
    response_model=OrganizationResponse,
)
async def suspend_organization(
    organization_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    organization, membership = await require_organization_membership(
        organization_id,
        current_user,
        db,
    )

    if membership.role != "owner":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the organization owner can suspend it.",
        )

    organization = await change_organization_status(
        db,
        organization,
        "suspended",
    )

    return organization_response(
        organization,
        membership.role,
    )


# --------------------------------------------------
# REACTIVATE ORGANIZATION
# --------------------------------------------------

@router.post(
    "/{organization_id}/reactivate",
    response_model=OrganizationResponse,
)
async def reactivate_organization(
    organization_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    organization, membership = await require_organization_membership(
        organization_id,
        current_user,
        db,
    )

    if membership.role != "owner":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the organization owner can reactivate it.",
        )

    organization = await change_organization_status(
        db,
        organization,
        "active",
    )

    return organization_response(
        organization,
        membership.role,
    )