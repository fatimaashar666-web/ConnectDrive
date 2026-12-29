
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.app import App
from app.schemas.app import AppCreate, AppUpdate


async def create_app(
    db: AsyncSession,
    data: AppCreate,
    created_by_user_id: UUID,
) -> App:
    app = App(
        organization_id=data.organization_id,
        created_by_user_id=created_by_user_id,
        name=data.name,
        slug=data.slug,
        description=data.description,
    )

    db.add(app)

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise ValueError(
            "App slug already exists or organization/user is invalid."
        )

    await db.refresh(app)

    return app


async def get_apps(
    db: AsyncSession,
    organization_id: UUID,
) -> list[App]:
    query = (
        select(App)
        .where(App.organization_id == organization_id)
        .order_by(App.created_at.desc())
    )

    result = await db.scalars(query)

    return list(result.all())


async def get_app_by_id(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
) -> App | None:
    query = select(App).where(
        App.id == app_id,
        App.organization_id == organization_id,
    )

    return await db.scalar(query)


async def update_app(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    data: AppUpdate,
) -> App:
    app = await get_app_by_id(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
    )

    if app is None:
        raise ValueError("App not found.")

    update_data = data.model_dump(exclude_unset=True)

    if not update_data:
        raise ValueError("At least one field must be provided.")

    for field, value in update_data.items():
        if value is not None:
            setattr(app, field, value)
        elif field == "description":
            app.description = None

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise ValueError("App slug already exists in this organization.")

    await db.refresh(app)

    return app


async def change_app_status(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    new_status: str,
) -> App:
    app = await get_app_by_id(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
    )

    if app is None:
        raise ValueError("App not found.")

    app.status = new_status

    await db.commit()
    await db.refresh(app)

    return app
