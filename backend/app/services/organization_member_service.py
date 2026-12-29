import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.organization import Organization
from app.models.organization_invite import OrganizationInvite
from app.models.organization_member import OrganizationMember
from app.models.user import User


INVITATION_EXPIRY_DAYS = 7


def hash_invitation_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


async def list_organization_members(
    db: AsyncSession,
    organization_id: UUID,
):
    result = await db.execute(
        select(OrganizationMember, User)
        .join(User, User.id == OrganizationMember.user_id)
        .where(
            OrganizationMember.organization_id == organization_id,
            OrganizationMember.status == "active",
        )
        .order_by(OrganizationMember.created_at.asc())
    )

    return result.all()


async def create_organization_invite(
    db: AsyncSession,
    organization_id: UUID,
    invited_by_user_id: UUID,
    email: str,
    role: str,
):
    email = email.strip().lower()

    # Check whether this email already belongs to an active member.
    existing_member_result = await db.execute(
        select(OrganizationMember)
        .join(User, User.id == OrganizationMember.user_id)
        .where(
            OrganizationMember.organization_id == organization_id,
            User.email == email,
            OrganizationMember.status == "active",
        )
    )

    if existing_member_result.scalar_one_or_none() is not None:
        raise ValueError("This user is already an active organization member.")

    # Check for an existing pending invitation.
    existing_invite_result = await db.execute(
        select(OrganizationInvite).where(
            OrganizationInvite.organization_id == organization_id,
            OrganizationInvite.email == email,
            OrganizationInvite.status == "pending",
        )
    )

    existing_invite = existing_invite_result.scalar_one_or_none()

    now = datetime.now(timezone.utc)

    if existing_invite is not None:
        if existing_invite.expires_at > now:
            raise ValueError("A pending invitation already exists for this email.")

        existing_invite.status = "expired"

    # Generate a secure, random invitation token.
    invitation_token = secrets.token_urlsafe(32)
    token_hash = hash_invitation_token(invitation_token)

    invite = OrganizationInvite(
        organization_id=organization_id,
        invited_by_user_id=invited_by_user_id,
        email=email,
        role=role,
        token_hash=token_hash,
        status="pending",
        expires_at=now + timedelta(days=INVITATION_EXPIRY_DAYS),
    )

    db.add(invite)

    await db.commit()
    await db.refresh(invite)

    return invite, invitation_token


async def list_organization_invites(
    db: AsyncSession,
    organization_id: UUID,
):
    result = await db.execute(
        select(OrganizationInvite)
        .where(
            OrganizationInvite.organization_id == organization_id,
        )
        .order_by(OrganizationInvite.created_at.desc())
    )

    return result.scalars().all()


async def revoke_organization_invite(
    db: AsyncSession,
    organization_id: UUID,
    invite_id: UUID,
):
    result = await db.execute(
        select(OrganizationInvite).where(
            OrganizationInvite.id == invite_id,
            OrganizationInvite.organization_id == organization_id,
            OrganizationInvite.status == "pending",
        )
    )

    invite = result.scalar_one_or_none()

    if invite is None:
        raise ValueError("Pending invitation not found.")

    invite.status = "revoked"

    await db.commit()
    await db.refresh(invite)

    return invite


async def accept_organization_invite(
    db: AsyncSession,
    user: User,
    token: str,
):
    token_hash = hash_invitation_token(token)

    result = await db.execute(
        select(OrganizationInvite).where(
            OrganizationInvite.token_hash == token_hash,
            OrganizationInvite.status == "pending",
        )
    )

    invite = result.scalar_one_or_none()

    if invite is None:
        raise ValueError("Invalid or already-used invitation token.")

    now = datetime.now(timezone.utc)

    if invite.expires_at <= now:
        invite.status = "expired"
        await db.commit()
        raise ValueError("This invitation has expired.")

    if user.email.strip().lower() != invite.email:
        raise ValueError(
            "This invitation was sent to a different email address."
        )

    # Invitations cannot be accepted into suspended organizations.
    organization_result = await db.execute(
        select(Organization).where(
            Organization.id == invite.organization_id,
        )
    )

    organization = organization_result.scalar_one_or_none()

    if organization is None or organization.status != "active":
        raise ValueError("This organization is not active.")

    # Check whether the user already has a membership.
    member_result = await db.execute(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == invite.organization_id,
            OrganizationMember.user_id == user.id,
        )
    )

    membership = member_result.scalar_one_or_none()

    if membership is not None:
        if membership.status == "active":
            raise ValueError("You are already a member of this organization.")

        membership.status = "active"
        membership.role = invite.role
        membership.joined_at = now

    else:
        membership = OrganizationMember(
            organization_id=invite.organization_id,
            user_id=user.id,
            role=invite.role,
            status="active",
            joined_at=now,
        )

        db.add(membership)

    invite.status = "accepted"
    invite.accepted_at = now

    await db.commit()
    await db.refresh(membership)

    return membership


async def update_organization_member_role(
    db: AsyncSession,
    organization_id: UUID,
    member_id: UUID,
    new_role: str,
):
    result = await db.execute(
        select(OrganizationMember).where(
            OrganizationMember.id == member_id,
            OrganizationMember.organization_id == organization_id,
            OrganizationMember.status == "active",
        )
    )

    member = result.scalar_one_or_none()

    if member is None:
        raise ValueError("Active organization member not found.")

    if member.role == "owner":
        raise ValueError("The organization owner's role cannot be changed.")

    member.role = new_role

    await db.commit()
    await db.refresh(member)

    return member


async def remove_organization_member(
    db: AsyncSession,
    organization_id: UUID,
    member_id: UUID,
):
    result = await db.execute(
        select(OrganizationMember).where(
            OrganizationMember.id == member_id,
            OrganizationMember.organization_id == organization_id,
            OrganizationMember.status == "active",
        )
    )

    member = result.scalar_one_or_none()

    if member is None:
        raise ValueError("Active organization member not found.")

    if member.role == "owner":
        raise ValueError("The organization owner cannot be removed.")

    member.status = "suspended"

    await db.commit()

    return member