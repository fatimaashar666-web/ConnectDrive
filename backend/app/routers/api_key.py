from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import get_current_user
from app.core.authorization import require_app_access
from app.db.dependencies import get_db
from app.models.user import User
from app.schemas.api_key import (
    ApiKeyCreate,
    ApiKeyCreatedResponse,
    ApiKeyResponse,
)
from app.services.api_key_service import (
    create_app_api_key,
    delete_revoked_app_api_key,
    get_app_api_key,
    list_app_api_keys,
    revoke_app_api_key,
)


router = APIRouter(
    prefix="/apps/{app_id}/api-keys",
    tags=["API Keys"],
)


async def verify_app_access(
    db: AsyncSession,
    organization_id: UUID,
    app_id: UUID,
    user_id: UUID,
) -> None:
    await require_app_access(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
        user_id=user_id,
    )


@router.post(
    "",
    response_model=ApiKeyCreatedResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_api_key_endpoint(
    app_id: UUID,
    payload: ApiKeyCreate,
    organization_id: UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )

    api_key, raw_key = await create_app_api_key(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
        user_id=current_user.id,
        name=payload.name,
        key_type=payload.key_type,
        expires_at=payload.expires_at,
    )

    response_data = ApiKeyResponse.model_validate(api_key).model_dump()

    return ApiKeyCreatedResponse(
        **response_data,
        api_key=raw_key,
    )

@router.get(
    "",
    response_model=list[ApiKeyResponse],
)
async def list_api_keys_endpoint(
    app_id: UUID,
    organization_id: UUID = Query(...),
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )

    return await list_app_api_keys(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{key_id}",
    response_model=ApiKeyResponse,
)
async def get_api_key_endpoint(
    app_id: UUID,
    key_id: UUID,
    organization_id: UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )

    return await get_app_api_key(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
        key_id=key_id,
    )


@router.post(
    "/{key_id}/revoke",
    response_model=ApiKeyResponse,
)
async def revoke_api_key_endpoint(
    app_id: UUID,
    key_id: UUID,
    organization_id: UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_app_access(
        db,
        organization_id,
        app_id,
        current_user.id,
    )

    return await revoke_app_api_key(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
        key_id=key_id,
    )


@router.delete("/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_revoked_api_key_endpoint(
    app_id: UUID,
    key_id: UUID,
    organization_id: UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_app_access(db, organization_id, app_id, current_user.id)
    await delete_revoked_app_api_key(
        db=db,
        organization_id=organization_id,
        app_id=app_id,
        key_id=key_id,
    )
