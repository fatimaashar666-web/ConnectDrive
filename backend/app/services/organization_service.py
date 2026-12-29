import re
import uuid

from datetime import datetime, timezone
from typing import Any, cast

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.organization import Organization
from app.models.organization_member import OrganizationMember
from app.models.user import User


def generate_slug(name: str) -> str:
    slug = name.strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    slug = slug.strip("-")

    return slug or "organization"


async def create_organization(
    db: AsyncSession,
    user: User,
    name: str,
    slug: str | None = None,
) -> Organization:
    organization = Organization(
        id=uuid.uuid4(),
        name=name,
        slug=slug or generate_slug(name),
        created_by_user_id=user.id,
        status="active",
    )

    db.add(organization)

    await db.flush()

    membership = OrganizationMember(
        id=uuid.uuid4(),
        organization_id=organization.id,
        user_id=user.id,
        role="owner",
        status="active",
        joined_at=datetime.now(timezone.utc),
    )

    db.add(membership)

    try:
        await db.commit()
        await db.refresh(organization)

    except IntegrityError:
        await db.rollback()
        raise

    return organization


async def get_user_organizations(
    db: AsyncSession,
    user_id: uuid.UUID,
):
    result = await db.execute(
        select(
            Organization,
            OrganizationMember.role,
        )
        .join(
            OrganizationMember,
            OrganizationMember.organization_id == Organization.id,
        )
        .where(
            OrganizationMember.user_id == user_id,
            OrganizationMember.status == "active",
        )
        .order_by(Organization.created_at.desc())
    )

    return result.all()


async def get_organization_membership(
    db: AsyncSession,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
):
    result = await db.execute(
        select(
            Organization,
            OrganizationMember,
        )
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

    return result.one_or_none()


async def update_organization(
    db: AsyncSession,
    organization: Organization,
    data: dict,
) -> Organization:
    for field, value in data.items():
        if value is not None:
            setattr(organization, field, value)

    try:
        await db.commit()
        await db.refresh(organization)

    except IntegrityError:
        await db.rollback()
        raise

    return organization


async def change_organization_status(
    db: AsyncSession,
    organization: Organization,
    new_status: str,
) -> Organization:
    organization.status = new_status

    await db.commit()
    await db.refresh(organization)

    return organization