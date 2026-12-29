import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.template import Template
from app.schemas.template import TemplateCreate, TemplateUpdate


async def create_template(
    db: AsyncSession,
    organization_id: uuid.UUID,
    app_id: uuid.UUID,
    template_data: TemplateCreate,
) -> Template:
    template = Template(
        organization_id=organization_id,
        app_id=app_id,
        **template_data.model_dump(),
    )

    db.add(template)
    await db.commit()
    await db.refresh(template)

    return template


async def get_templates(
    db: AsyncSession,
    organization_id: uuid.UUID,
    app_id: uuid.UUID,
) -> list[Template]:
    statement = (
        select(Template)
        .where(
            Template.organization_id == organization_id,
            Template.app_id == app_id,
        )
        .order_by(Template.created_at.desc())
    )

    result = await db.scalars(statement)
    return list(result.all())


async def get_template_by_id(
    db: AsyncSession,
    organization_id: uuid.UUID,
    app_id: uuid.UUID,
    template_id: uuid.UUID,
) -> Template | None:
    statement = select(Template).where(
        Template.organization_id == organization_id,
        Template.app_id == app_id,
        Template.id == template_id,
    )

    return await db.scalar(statement)


async def update_template(
    db: AsyncSession,
    template: Template,
    template_data: TemplateUpdate,
) -> Template:
    update_data = template_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(template, field, value)

    await db.commit()
    await db.refresh(template)

    return template


async def delete_template(
    db: AsyncSession,
    template: Template,
) -> None:
    await db.delete(template)
    await db.commit()
