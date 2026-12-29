from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.contact import Contact
from app.schemas.contact import ContactCreate, ContactUpdate


async def create_contact(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    payload: ContactCreate,
) -> Contact:
    full_name = payload.full_name

    if not full_name:
        full_name = " ".join(
            part
            for part in (payload.first_name, payload.last_name)
            if part
        ) or None

    contact = Contact(
        organization_id=organization_id,
        app_id=app_id,
        external_id=payload.external_id,
        first_name=payload.first_name,
        last_name=payload.last_name,
        full_name=full_name,
        custom_attributes=payload.custom_attributes,
        status="active",
    )

    db.add(contact)
    await db.commit()
    await db.refresh(contact)

    return contact


async def list_contacts(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    limit: int = 50,
    offset: int = 0,
    search: str | None = None,
    contact_status: str = "active",
) -> list[Contact]:
    statement = select(Contact).where(
        Contact.organization_id == organization_id,
        Contact.app_id == app_id,
        Contact.status == contact_status,
    )

    if search:
        search_term = f"%{search.strip()}%"
        statement = statement.where(
            or_(
                Contact.full_name.ilike(search_term),
                Contact.first_name.ilike(search_term),
                Contact.last_name.ilike(search_term),
                Contact.external_id.ilike(search_term),
            )
        )

    statement = (
        statement
        .order_by(Contact.created_at.desc())
        .limit(limit)
        .offset(offset)
    )

    result = await db.scalars(statement)
    return list(result.all())


async def count_contacts(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    search: str | None = None,
    contact_status: str = "active",
) -> int:
    statement = select(func.count(Contact.id)).where(
        Contact.organization_id == organization_id,
        Contact.app_id == app_id,
        Contact.status == contact_status,
    )

    if search:
        search_term = f"%{search.strip()}%"
        statement = statement.where(
            or_(
                Contact.full_name.ilike(search_term),
                Contact.first_name.ilike(search_term),
                Contact.last_name.ilike(search_term),
                Contact.external_id.ilike(search_term),
            )
        )

    return int((await db.scalar(statement)) or 0)


async def get_contact(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    contact_id: UUID,
) -> Contact | None:
    return await db.scalar(
        select(Contact).where(
            Contact.id == contact_id,
            Contact.organization_id == organization_id,
            Contact.app_id == app_id,
        )
    )


async def update_contact(
    db: AsyncSession,
    contact: Contact,
    payload: ContactUpdate,
) -> Contact:
    changes = payload.model_dump(exclude_unset=True)

    for field, value in changes.items():
        setattr(contact, field, value)

    if (
        "full_name" not in changes
        and (
            "first_name" in changes
            or "last_name" in changes
        )
    ):
        contact.full_name = " ".join(
            part
            for part in (contact.first_name, contact.last_name)
            if part
        ) or None

    await db.commit()
    await db.refresh(contact)

    return contact


async def archive_contact(
    db: AsyncSession,
    contact: Contact,
) -> Contact:
    contact.status = "archived"

    await db.commit()
    await db.refresh(contact)

    return contact


async def import_contacts(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    rows: list[tuple[int, ContactCreate]],
) -> tuple[int, list[int]]:
    """
    Import validated contacts.

    Returns:
        imported_count, duplicate_row_numbers
    """
    if not rows:
        return 0, []

    external_ids: set[str] = {
        payload.external_id
        for _, payload in rows
        if payload.external_id is not None
    }

    existing_ids: set[str] = set()

    if external_ids:
        result = await db.scalars(
            select(Contact.external_id).where(
                Contact.organization_id == organization_id,
                Contact.app_id == app_id,
                Contact.external_id.in_(external_ids),
            )
        )

        existing_ids = {
            external_id
            for external_id in result.all()
            if external_id is not None
        }

    seen_ids: set[str] = set(existing_ids)
    seen_ids = set(existing_ids)
    contacts_to_create: list[Contact] = []
    duplicate_rows: list[int] = []

    for row_number, payload in rows:
        if payload.external_id:
            if payload.external_id in seen_ids:
                duplicate_rows.append(row_number)
                continue

            seen_ids.add(payload.external_id)

        full_name = payload.full_name

        if not full_name:
            full_name = " ".join(
                part
                for part in (payload.first_name, payload.last_name)
                if part
            ) or None

        contacts_to_create.append(
            Contact(
                organization_id=organization_id,
                app_id=app_id,
                external_id=payload.external_id,
                first_name=payload.first_name,
                last_name=payload.last_name,
                full_name=full_name,
                custom_attributes=payload.custom_attributes,
                status="active",
            )
        )

    if not contacts_to_create:
        return 0, duplicate_rows

    db.add_all(contacts_to_create)

    await db.commit()

    return len(contacts_to_create), duplicate_rows


async def export_contacts(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
) -> list[Contact]:
    result = await db.scalars(
        select(Contact)
        .where(
            Contact.organization_id == organization_id,
            Contact.app_id == app_id,
        )
        .order_by(Contact.created_at.asc())
    )

    return list(result.all())
