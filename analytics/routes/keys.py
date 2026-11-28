"""API Key routes: CRUD and rate limit info."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from analytics.config import _get_rate_limit_info, settings
from analytics.database import get_db
from analytics.models import ApiKey
from analytics.schemas import ApiKeyCreate, ApiKeyRead, Message, RateLimitInfo

router = APIRouter()


@router.post("", response_model=ApiKeyRead, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    key_in: ApiKeyCreate, db: AsyncSession = Depends(get_db)
) -> ApiKeyRead:
    """Create a new API key."""
    import secrets

    key = secrets.token_urlsafe(32)
    api_key = ApiKey(
        key=key,
        name=key_in.name,
        rate_limit=key_in.rate_limit,
        active=True,
    )
    db.add(api_key)
    await db.commit()
    await db.refresh(api_key)
    return api_key


@router.get("", response_model=list[ApiKeyRead])
async def list_api_keys(
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    active: bool | None = Query(None),
) -> list[ApiKeyRead]:
    """List all API keys."""
    query = select(ApiKey)
    if active is not None:
        query = query.where(ApiKey.active == active)
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()  # type: ignore[return-value]


@router.get("/{key_id}", response_model=ApiKeyRead)
async def get_api_key(key_id: int, db: AsyncSession = Depends(get_db)) -> ApiKeyRead:
    """Get an API key by ID."""
    result = await db.execute(select(ApiKey).where(ApiKey.id == key_id))
    key = result.scalar_one_or_none()
    if not key:
        raise HTTPException(status_code=404, detail="API key not found")
    return key


@router.patch("/{key_id}", response_model=ApiKeyRead)
async def update_api_key(
    key_id: int,
    active: bool | None = Query(None),
    rate_limit: int | None = Query(None, gt=0),
    db: AsyncSession = Depends(get_db),
) -> ApiKeyRead:
    """Update an API key."""
    result = await db.execute(select(ApiKey).where(ApiKey.id == key_id))
    key = result.scalar_one_or_none()
    if not key:
        raise HTTPException(status_code=404, detail="API key not found")
    if active is not None:
        key.active = active
    if rate_limit is not None:
        key.rate_limit = rate_limit
    await db.commit()
    await db.refresh(key)
    return key


@router.delete("/{key_id}", response_model=Message)
async def delete_api_key(key_id: int, db: AsyncSession = Depends(get_db)) -> Message:
    """Delete an API key."""
    result = await db.execute(select(ApiKey).where(ApiKey.id == key_id))
    key = result.scalar_one_or_none()
    if not key:
        raise HTTPException(status_code=404, detail="API key not found")
    await db.delete(key)
    await db.commit()
    return Message(detail="API key deleted successfully")


@router.get("/{key_id}/rate-limit", response_model=RateLimitInfo)
async def get_rate_limit_info(
    key_id: int, db: AsyncSession = Depends(get_db)
) -> RateLimitInfo:
    """Get rate limit info for an API key."""
    result = await db.execute(select(ApiKey).where(ApiKey.id == key_id))
    key = result.scalar_one_or_none()
    if not key:
        raise HTTPException(status_code=404, detail="API key not found")

    requests_remaining, reset_at = _get_rate_limit_info(
        key.key, key.rate_limit, settings.RATE_LIMIT_WINDOW_SECONDS
    )

    return RateLimitInfo(
        api_key=key.key,
        requests_remaining=requests_remaining,
        reset_at=reset_at,
    )
