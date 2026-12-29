from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.authorization import require_app_access
from app.db.dependencies import get_db
from app.models.campaign import Campaign
from app.models.segment import Segment
from app.models.segment_rule import SegmentRule
from app.models.user import User
from app.schemas.segment import (
    SegmentContactResponse,
    SegmentCreate,
    SegmentResponse,
    SegmentRuleCreate,
    SegmentRuleResponse,
)
from app.services.segment_service import (
    count_segment_contacts,
    get_segment_contacts,
)


router = APIRouter(
    prefix="/segments",
    tags=["Segments"],
)


@router.post(
    "",
    response_model=SegmentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_segment(
    organization_id: UUID,
    app_id: UUID,
    payload: SegmentCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )

    segment = Segment(
        organization_id=organization_id,
        app_id=app_id,
        name=payload.name,
        description=payload.description,
        segment_type=payload.segment_type,
        status="active",
    )

    db.add(segment)

    try:
        await db.commit()
        await db.refresh(segment)
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A segment with this name may already exist.",
        ) from exc

    return segment


@router.get(
    "",
    response_model=list[SegmentResponse],
)
async def list_segments(
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )

    result = await db.scalars(
        select(Segment)
        .where(
            Segment.organization_id == organization_id,
            Segment.app_id == app_id,
        )
        .order_by(Segment.created_at.desc())
    )

    return list(result.all())

@router.post(
    "/{segment_id}/rules",
    response_model=SegmentRuleResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_segment_rule(
    segment_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    payload: SegmentRuleCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )

    segment = await db.scalar(
        select(Segment).where(
            Segment.id == segment_id,
            Segment.organization_id == organization_id,
            Segment.app_id == app_id,
            Segment.status == "active",
            Segment.segment_type == "dynamic",
        )
    )

    if segment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active dynamic segment not found.",
        )

    rule = SegmentRule(
        organization_id=organization_id,
        app_id=app_id,
        segment_id=segment_id,
        field=payload.field,
        operator=payload.operator,
        value=payload.value,
        logical_group=payload.logical_group,
        position=payload.position,
    )

    db.add(rule)

    try:
        await db.commit()
        await db.refresh(rule)
    except Exception:
        await db.rollback()
        raise

    return rule


@router.get(
    "/{segment_id}/rules",
    response_model=list[SegmentRuleResponse],
)
async def list_segment_rules(
    segment_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )

    segment = await db.scalar(
        select(Segment).where(
            Segment.id == segment_id,
            Segment.organization_id == organization_id,
            Segment.app_id == app_id,
        )
    )

    if segment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Segment not found.",
        )

    result = await db.scalars(
        select(SegmentRule)
        .where(
            SegmentRule.segment_id == segment_id,
            SegmentRule.organization_id == organization_id,
            SegmentRule.app_id == app_id,
        )
        .order_by(
            SegmentRule.logical_group,
            SegmentRule.position,
        )
    )

    return list(result.all())


@router.get(
    "/{segment_id}/contacts",
    response_model=list[SegmentContactResponse],
)
async def list_segment_contacts(
    segment_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )

    try:
        return await get_segment_contacts(
            session=db,
            organization_id=organization_id,
            app_id=app_id,
            segment_id=segment_id,
            limit=limit,
            offset=offset,
        )
    except ValueError as error:
        message = str(error)
        error_status = (
            status.HTTP_404_NOT_FOUND
            if "not found" in message.lower()
            else status.HTTP_422_UNPROCESSABLE_CONTENT
        )
        raise HTTPException(
            status_code=error_status,
            detail=message,
        ) from error


@router.get("/{segment_id}/count")
async def get_segment_contact_count(
    segment_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )

    try:
        total = await count_segment_contacts(
            session=db,
            organization_id=organization_id,
            app_id=app_id,
            segment_id=segment_id,
        )
    except ValueError as error:
        message = str(error)
        error_status = (
            status.HTTP_404_NOT_FOUND
            if "not found" in message.lower()
            else status.HTTP_422_UNPROCESSABLE_CONTENT
        )
        raise HTTPException(
            status_code=error_status,
            detail=message,
        ) from error

    return {
        "segment_id": segment_id,
        "total": total,
    }

@router.delete("/{segment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_segment(
    segment_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(db, organization_id, app_id, current_user.id)
    segment = await db.scalar(
        select(Segment).where(
            Segment.id == segment_id,
            Segment.organization_id == organization_id,
            Segment.app_id == app_id,
        )
    )
    if segment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Segment not found.")

    is_referenced = await db.scalar(
        select(Campaign.id).where(
            Campaign.organization_id == organization_id,
            Campaign.app_id == app_id,
            Campaign.segment_id == segment_id,
        ).limit(1)
    )
    if is_referenced is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This segment is used by a campaign. Remove or change the campaign's segment before deleting it.",
        )

    await db.delete(segment)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This segment is still in use and cannot be deleted.",
        ) from exc


@router.delete(
    "/{segment_id}/rules/{rule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_segment_rule(
    segment_id: UUID,
    rule_id: UUID,
    organization_id: UUID,
    app_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await require_app_access(db, organization_id, app_id, current_user.id)
    rule = await db.scalar(
        select(SegmentRule).where(
            SegmentRule.id == rule_id,
            SegmentRule.segment_id == segment_id,
            SegmentRule.organization_id == organization_id,
            SegmentRule.app_id == app_id,
        )
    )
    if rule is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Segment rule not found.",
        )
    await db.delete(rule)
    await db.commit()

