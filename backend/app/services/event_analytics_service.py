from datetime import datetime
from uuid import UUID
from sqlalchemy import Date, cast
from sqlalchemy import distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.event import Event


async def get_event_analytics(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    occurred_after: datetime | None = None,
    occurred_before: datetime | None = None,
    contact_id: UUID | None = None,
) -> dict:
    filters = [
        Event.organization_id == organization_id,
        Event.app_id == app_id,
    ]

    if occurred_after is not None:
        filters.append(Event.occurred_at >= occurred_after)

    if occurred_before is not None:
        filters.append(Event.occurred_at <= occurred_before)

    if contact_id is not None:
        filters.append(Event.contact_id == contact_id)

    total_events = await db.scalar(
        select(func.count(Event.id)).where(*filters)
    )

    unique_event_names = await db.scalar(
        select(func.count(distinct(Event.name))).where(*filters)
    )

    unique_contacts = await db.scalar(
        select(func.count(distinct(Event.contact_id))).where(
            *filters,
            Event.contact_id.is_not(None),
        )
    )

    event_result = await db.execute(
        select(
            Event.name,
            func.count(Event.id).label("count"),
        )
        .where(*filters)
        .group_by(Event.name)
        .order_by(func.count(Event.id).desc(), Event.name.asc())
    )

    event_counts = [
        {"name": name, "count": count}
        for name, count in event_result.all()
    ]

    daily_date = cast(Event.occurred_at, Date)
    daily_result = await db.execute(
        select(
            daily_date.label("date"),
            func.count(Event.id).label("count"),
        )
        .where(*filters)
        .group_by(daily_date)
        .order_by(daily_date)
    )

    daily_counts = [
        {"date": event_date, "count": count}
        for event_date, count in daily_result.all()
    ]

    source_result = await db.execute(
        select(
            Event.source,
            func.count(Event.id).label("count"),
        )
        .where(*filters)
        .group_by(Event.source)
        .order_by(func.count(Event.id).desc(), Event.source.asc())
    )

    source_counts = [
        {"source": source, "count": count}
        for source, count in source_result.all()
    ]

    return {
        "total_events": total_events or 0,
        "unique_event_names": unique_event_names or 0,
        "unique_contacts": unique_contacts or 0,
        "event_counts": event_counts,
        "daily_counts": daily_counts,
        "source_counts": source_counts,
    }
