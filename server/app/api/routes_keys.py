from datetime import datetime, timezone
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_user
from app.core.config import settings
from app.core.security import generate_api_key
from app.db.models import ApiKey, User
from app.db.session import get_async_session
from app.schemas.api_keys import ApiKeyCreate, ApiKeyCreateResponse, ApiKeyRead, ApiKeyRotateResponse

router = APIRouter(prefix="/api-keys", tags=["api-keys"], dependencies=[Depends(require_user)])


@router.post("", response_model=ApiKeyCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    payload: ApiKeyCreate,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(get_async_session),
) -> ApiKeyCreateResponse:
    key_id = uuid4()
    raw_key, hashed, salt = generate_api_key(key_id, settings.api_key_pepper)
    api_key = ApiKey(
        id=key_id,
        user_id=user.id,
        name=payload.name,
        hashed_key=hashed,
        salt=salt,
        active=True,
    )
    session.add(api_key)
    await session.commit()
    await session.refresh(api_key)
    return ApiKeyCreateResponse(
        id=api_key.id,
        name=api_key.name,
        active=api_key.active,
        created_at=api_key.created_at,
        revoked_at=api_key.revoked_at,
        raw_key=raw_key,
    )


@router.get("", response_model=list[ApiKeyRead])
async def list_api_keys(
    user: User = Depends(require_user),
    session: AsyncSession = Depends(get_async_session),
) -> list[ApiKeyRead]:
    result = await session.execute(
        select(ApiKey).where(ApiKey.user_id == user.id).order_by(ApiKey.created_at.desc())
    )
    return list(result.scalars().all())


@router.post("/{key_id}/revoke", response_model=ApiKeyRead)
async def revoke_api_key(
    key_id: UUID,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(get_async_session),
) -> ApiKeyRead:
    result = await session.execute(
        select(ApiKey).where(ApiKey.id == key_id, ApiKey.user_id == user.id)
    )
    api_key = result.scalar_one_or_none()
    if not api_key:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API key not found")
    if api_key.active:
        api_key.active = False
        api_key.revoked_at = datetime.now(timezone.utc)
        await session.commit()
        await session.refresh(api_key)
    return api_key


@router.post("/{key_id}/rotate", response_model=ApiKeyRotateResponse)
async def rotate_api_key(
    key_id: UUID,
    user: User = Depends(require_user),
    session: AsyncSession = Depends(get_async_session),
) -> ApiKeyRotateResponse:
    result = await session.execute(
        select(ApiKey).where(ApiKey.id == key_id, ApiKey.user_id == user.id)
    )
    api_key = result.scalar_one_or_none()
    if not api_key:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API key not found")
    if not api_key.active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="API key already revoked")

    api_key.active = False
    api_key.revoked_at = datetime.now(timezone.utc)

    new_key_id = uuid4()
    raw_key, hashed, salt = generate_api_key(new_key_id, settings.api_key_pepper)
    new_key = ApiKey(
        id=new_key_id,
        user_id=user.id,
        name=api_key.name,
        hashed_key=hashed,
        salt=salt,
        active=True,
    )

    session.add(new_key)
    await session.commit()
    await session.refresh(new_key)

    return ApiKeyRotateResponse(
        old_key_id=api_key.id,
        new_key_id=new_key.id,
        name=new_key.name,
        created_at=new_key.created_at,
        raw_key=raw_key,
    )
