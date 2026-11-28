"""Event routes: ingest, list, get events."""

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from analytics.config import _check_rate_limit, settings
from analytics.database import get_db
from analytics.models import ApiKey, Event
from analytics.schemas import EventCreate, EventRead, Message

router = APIRouter()


@router.post("", response_model=EventRead, status_code=status.HTTP_201_CREATED)
async def ingest_event(
    event_in: EventCreate,
    api_key: str = Query(..., description="API key for rate limiting"),
    db: AsyncSession = Depends(get_db),
) -> EventRead:
    """Ingest an analytics event."""
    result = await db.execute(select(ApiKey).where(ApiKey.key == api_key))
    key = result.scalar_one_or_none()
    if not key:
        raise HTTPException(status_code=401, detail="Invalid API key")
    if not key.active:
        raise HTTPException(status_code=403, detail="API key is inactive")

    if not _check_rate_limit(
        api_key, key.rate_limit, settings.RATE_LIMIT_WINDOW_SECONDS
    ):
        raise HTTPException(status_code=429, detail="Rate limit exceeded")

    import json

    event = Event(
        api_key_id=key.id,
        event_type=event_in.event_type,
        payload=json.dumps(event_in.payload),
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)

    return event


@router.get("", response_model=list[EventRead])
async def list_events(
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    event_type: str | None = Query(None),
    api_key: str | None = Query(None),
    start: datetime | None = Query(None),
    end: datetime | None = Query(None),
) -> list[EventRead]:
    """List events with optional filters."""
    query = select(Event)
    if event_type is not None:
        query = query.where(Event.event_type == event_type)
    if api_key is not None:
        result = await db.execute(select(ApiKey).where(ApiKey.key == api_key))
        key = result.scalar_one_or_none()
        if key:
            query = query.where(Event.api_key_id == key.id)
    if start is not None:
        query = query.where(Event.received_at >= start)
    if end is not None:
        query = query.where(Event.received_at <= end)
    query = query.order_by(Event.received_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()  # type: ignore[return-value]


@router.get("/{event_id}", response_model=EventRead)
async def get_event(event_id: int, db: AsyncSession = Depends(get_db)) -> EventRead:
    """Get an event by ID."""
    result = await db.execute(select(Event).where(Event.id == event_id))
    event = result.scalar_one_or_none()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


@router.delete("/{event_id}", response_model=Message)
async def delete_event(event_id: int, db: AsyncSession = Depends(get_db)) -> Message:
    """Delete an event."""
    result = await db.execute(select(Event).where(Event.id == event_id))
    event = result.scalar_one_or_none()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    await db.delete(event)
    await db.commit()
    return Message(detail="Event deleted successfully")
