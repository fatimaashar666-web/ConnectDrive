from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.app import App
from app.models.organization import Organization
from app.models.organization_member import OrganizationMember


async def require_organization_membership(
    db: AsyncSession,
    organization_id: UUID,
    user_id: UUID,
) -> OrganizationMember:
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


async def require_app_access(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    user_id: UUID,
) -> tuple[App, OrganizationMember]:
    membership = await require_organization_membership(
        db=db,
        organization_id=organization_id,
        user_id=user_id,
    )

    app = await db.scalar(
        select(App).where(
            App.id == app_id,
            App.organization_id == organization_id,
        )
    )

    if app is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="App not found in this organization.",
        )

    return app, membership


async def require_app_permission(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    user_id: UUID,
    permission: str,
) -> tuple[App, OrganizationMember]:
    """Authorize a tenant member for an app action.

    The current membership model has owner/admin/member roles. Members may
    work with app resources, while sending campaigns is reserved for owners
    and admins until finer-grained roles are introduced.
    """
    app, membership = await require_app_access(
        db, organization_id, app_id, user_id
    )

    role_permissions = {
        "owner": {"*"},
        "admin": {"*"},
        "member": {"campaign:read", "campaign:create", "campaign:update"},
    }
    allowed = role_permissions.get(membership.role, set())

    if "*" not in allowed and permission not in allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to perform this action.",
        )

    return app, membership
