from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.contact import Contact
from app.models.contact_tag import ContactTag
from app.models.tag import Tag
from app.schemas.tag import TagCreate, TagUpdate


async def get_active_contact(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    contact_id: UUID,
) -> Contact | None:
    result = await db.execute(
        select(Contact).where(
            Contact.id == contact_id,
            Contact.organization_id == organization_id,
            Contact.app_id == app_id,
            Contact.status == "active",
        )
    )
    return result.scalar_one_or_none()


async def create_tag(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    data: TagCreate,
) -> Tag:
    tag = Tag(
        organization_id=organization_id,
        app_id=app_id,
        name=data.name,
        description=data.description,
        color=data.color,
    )

    db.add(tag)
    await db.commit()
    await db.refresh(tag)

    return tag


async def list_tags(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    skip: int = 0,
    limit: int = 100,
) -> list[Tag]:
    result = await db.execute(
        select(Tag)
        .where(
            Tag.organization_id == organization_id,
            Tag.app_id == app_id,
        )
        .order_by(Tag.name.asc())
        .offset(skip)
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_tag(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    tag_id: UUID,
) -> Tag | None:
    result = await db.execute(
        select(Tag).where(
            Tag.id == tag_id,
            Tag.organization_id == organization_id,
            Tag.app_id == app_id,
        )
    )
    return result.scalar_one_or_none()


async def update_tag(
    db: AsyncSession,
    tag: Tag,
    data: TagUpdate,
) -> Tag:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(tag, field, value)

    await db.commit()
    await db.refresh(tag)

    return tag


async def delete_tag(
    db: AsyncSession,
    tag: Tag,
) -> None:
    await db.delete(tag)
    await db.commit()


async def list_contact_tags(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    contact_id: UUID,
) -> list[Tag]:
    result = await db.execute(
        select(Tag)
        .join(
            ContactTag,
            ContactTag.tag_id == Tag.id,
        )
        .where(
            ContactTag.organization_id == organization_id,
            ContactTag.app_id == app_id,
            ContactTag.contact_id == contact_id,
            Tag.organization_id == organization_id,
            Tag.app_id == app_id,
        )
        .order_by(Tag.name.asc())
    )
    return list(result.scalars().all())


async def attach_tag_to_contact(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    contact_id: UUID,
    tag_id: UUID,
) -> ContactTag:
    contact_tag = ContactTag(
        organization_id=organization_id,
        app_id=app_id,
        contact_id=contact_id,
        tag_id=tag_id,
    )

    db.add(contact_tag)
    await db.commit()
    await db.refresh(contact_tag)

    return contact_tag


async def remove_tag_from_contact(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    contact_id: UUID,
    tag_id: UUID,
) -> bool:
    result = await db.execute(
        select(ContactTag).where(
            ContactTag.organization_id == organization_id,
            ContactTag.app_id == app_id,
            ContactTag.contact_id == contact_id,
            ContactTag.tag_id == tag_id,
        )
    )
    contact_tag = result.scalar_one_or_none()

    if contact_tag is None:
        return False

    await db.delete(contact_tag)
    await db.commit()

    return True