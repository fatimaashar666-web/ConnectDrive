from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.db.dependencies import get_db
from app.models.organization import Organization
from app.models.organization_invite import OrganizationInvite
from app.models.organization_member import OrganizationMember
from app.models.user import User
from app.schemas.organization_invite import (
    OrganizationInviteAccept,
    OrganizationInviteCreate,
    OrganizationInviteCreatedResponse,
    OrganizationInviteResponse,
)
from app.schemas.organization_member import (
    OrganizationMemberActionResponse,
    OrganizationMemberResponse,
    OrganizationMemberRoleUpdate,
)
from app.services.organization_member_service import (
    accept_organization_invite,
    create_organization_invite,
    list_organization_invites,
    list_organization_members,
    remove_organization_member,
    revoke_organization_invite,
    update_organization_member_role,
)


router = APIRouter(
    prefix="/organizations",
    tags=["Organization Members & Invitations"],
)


async def get_actor_membership(
    db: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
):
    result = await db.execute(
        select(Organization, OrganizationMember)
        .join(
            OrganizationMember,
            OrganizationMember.organization_id == Organization.id,
        )
        .where(
            Organization.id == organization_id,
            OrganizationMember.user_id == user_id,
            OrganizationMember.status == "active",
        )
    )

    row = result.one_or_none()

    if row is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not an active member of this organization.",
        )

    organization, membership = row

    if organization.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This organization is suspended.",
        )

    return membership


async def require_owner_or_admin(
    db: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
):
    membership = await get_actor_membership(
        db,
        organization_id,
        user_id,
    )

    if membership.role not in ("owner", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only organization owners and admins can perform this action.",
        )

    return membership


# --------------------------------------------------
# ACCEPT INVITATION
# --------------------------------------------------

@router.post(
    "/invitations/accept",
    response_model=OrganizationMemberActionResponse,
)
async def accept_invitation(
    data: OrganizationInviteAccept,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        await accept_organization_invite(
            db=db,
            user=current_user,
            token=data.token,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )

    return {
        "message": "Organization invitation accepted successfully."
    }


# --------------------------------------------------
# LIST ORGANIZATION MEMBERS
# --------------------------------------------------

@router.get(
    "/{organization_id}/members",
    response_model=list[OrganizationMemberResponse],
)
async def get_organization_members(
    organization_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await get_actor_membership(
        db,
        organization_id,
        current_user.id,
    )

    rows = await list_organization_members(
        db,
        organization_id,
    )

    return [
        {
            "id": membership.id,
            "user_id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": membership.role,
            "status": membership.status,
            "joined_at": membership.joined_at,
            "created_at": membership.created_at,
        }
        for membership, user in rows
    ]


# --------------------------------------------------
# CREATE ORGANIZATION INVITATION
# --------------------------------------------------

@router.post(
    "/{organization_id}/invites",
    response_model=OrganizationInviteCreatedResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_invitation(
    organization_id: UUID,
    data: OrganizationInviteCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    actor_membership = await require_owner_or_admin(
        db,
        organization_id,
        current_user.id,
    )

    # Admins may invite members, but only owners may invite admins.
    if actor_membership.role == "admin" and data.role != "member":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admins can only invite members.",
        )

    try:
        invite, invitation_token = await create_organization_invite(
            db=db,
            organization_id=organization_id,
            invited_by_user_id=current_user.id,
            email=str(data.email).strip().lower(),
            role=data.role,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        )

    response_data = OrganizationInviteResponse.model_validate(invite).model_dump()

    response_data["invitation_token"] = invitation_token

    return response_data


# --------------------------------------------------
# LIST ORGANIZATION INVITATIONS
# --------------------------------------------------

@router.get(
    "/{organization_id}/invites",
    response_model=list[OrganizationInviteResponse],
)
async def get_organization_invites(
    organization_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_owner_or_admin(
        db,
        organization_id,
        current_user.id,
    )

    return await list_organization_invites(
        db,
        organization_id,
    )


# --------------------------------------------------
# REVOKE ORGANIZATION INVITATION
# --------------------------------------------------

@router.post(
    "/{organization_id}/invites/{invite_id}/revoke",
    response_model=OrganizationInviteResponse,
)
async def revoke_invitation(
    organization_id: UUID,
    invite_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    actor_membership = await require_owner_or_admin(
        db,
        organization_id,
        current_user.id,
    )

    invite_result = await db.execute(
        select(OrganizationInvite).where(
            OrganizationInvite.id == invite_id,
            OrganizationInvite.organization_id == organization_id,
            OrganizationInvite.status == "pending",
        )
    )

    existing_invite = invite_result.scalar_one_or_none()

    if existing_invite is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pending invitation not found.",
        )

    if (
        actor_membership.role == "admin"
        and existing_invite.role != "member"
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admins cannot revoke admin invitations.",
        )

    try:
        return await revoke_organization_invite(
            db,
            organization_id,
            invite_id,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )


# --------------------------------------------------
# UPDATE ORGANIZATION MEMBER ROLE
# --------------------------------------------------

@router.patch(
    "/{organization_id}/members/{member_id}/role",
    response_model=OrganizationMemberActionResponse,
)
async def change_member_role(
    organization_id: UUID,
    member_id: UUID,
    data: OrganizationMemberRoleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    actor_membership = await get_actor_membership(
        db,
        organization_id,
        current_user.id,
    )

    if actor_membership.role != "owner":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the organization owner can change member roles.",
        )

    try:
        await update_organization_member_role(
            db=db,
            organization_id=organization_id,
            member_id=member_id,
            new_role=data.role,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    return {
        "message": "Organization member role updated successfully."
    }


# --------------------------------------------------
# REMOVE ORGANIZATION MEMBER
# --------------------------------------------------

@router.delete(
    "/{organization_id}/members/{member_id}",
    response_model=OrganizationMemberActionResponse,
)
async def remove_member(
    organization_id: UUID,
    member_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    actor_membership = await get_actor_membership(
        db,
        organization_id,
        current_user.id,
    )

    target_result = await db.execute(
        select(OrganizationMember).where(
            OrganizationMember.id == member_id,
            OrganizationMember.organization_id == organization_id,
            OrganizationMember.status == "active",
        )
    )

    target_member = target_result.scalar_one_or_none()

    if target_member is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active organization member not found.",
        )

    if target_member.role == "owner":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The organization owner cannot be removed.",
        )

    # Admins can remove members, but not other admins.
    if (
        actor_membership.role == "admin"
        and target_member.role != "member"
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admins can only remove organization members.",
        )

    if actor_membership.role not in ("owner", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only owners and admins can remove members.",
        )

    try:
        await remove_organization_member(
            db,
            organization_id,
            member_id,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )

    return {
        "message": "Organization member removed successfully."
    }