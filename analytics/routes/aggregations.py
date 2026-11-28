"""Aggregation routes: event counts grouped by time period."""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from analytics.config import settings
from analytics.database import get_db
from analytics.models import Event
from analytics.schemas import AggregationPoint, AggregationRequest, AggregationResponse

router = APIRouter()

# Simple in-memory cache: cache_key -> (data, expiry)
_cache: dict[str, tuple[list[AggregationPoint], datetime]] = {}


def _get_cache(key: str) -> list[AggregationPoint] | None:
    """Get cached data if not expired."""
    if key not in _cache:
        return None
    data, expiry = _cache[key]
    if datetime.now(UTC) > expiry:
        del _cache[key]
        return None
    return data


def _set_cache(key: str, data: list[AggregationPoint], ttl_seconds: int) -> None:
    """Set cache with TTL."""
    _cache[key] = (data, datetime.now(UTC) + timedelta(seconds=ttl_seconds))


@router.post("", response_model=AggregationResponse)
async def aggregate_events(
    request: AggregationRequest,
    db: AsyncSession = Depends(get_db),
) -> AggregationResponse:
    """Aggregate event counts grouped by time period."""
    cache_key = (
        f"agg:{request.event_type or 'all'}:{request.period}:"
        f"{request.start or 'none'}:{request.end or 'none'}"
    )

    cached = _get_cache(cache_key)
    if cached is not None:
        return AggregationResponse(
            event_type=request.event_type,
            period=request.period,
            data=cached,
        )

    query = select(Event)
    if request.event_type is not None:
        query = query.where(Event.event_type == request.event_type)
    if request.start is not None:
        query = query.where(Event.received_at >= request.start)
    if request.end is not None:
        query = query.where(Event.received_at <= request.end)

    result = await db.execute(query)
    events = result.scalars().all()

    if not events:
        return AggregationResponse(
            event_type=request.event_type,
            period=request.period,
            data=[],
        )

    # Group events by period (hour or day)
    buckets: dict[str, int] = {}
    for event in events:
        ts = event.received_at
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=UTC)
        if request.period == "hour":
            bucket = ts.strftime("%Y-%m-%dT%H:00:00Z")
        else:  # day
            bucket = ts.strftime("%Y-%m-%dT00:00:00Z")
        buckets[bucket] = buckets.get(bucket, 0) + 1

    data = [
        AggregationPoint(period=period, count=count)
        for period, count in sorted(buckets.items())
    ]

    _set_cache(cache_key, data, settings.CACHE_TTL_SECONDS)

    return AggregationResponse(
        event_type=request.event_type,
        period=request.period,
        data=data,
    )


@router.get("/{event_type}", response_model=AggregationResponse)
async def aggregate_events_by_type(
    event_type: str,
    period: str = Query("hour", pattern="^(hour|day)$"),
    start: datetime | None = Query(None),
    end: datetime | None = Query(None),
    db: AsyncSession = Depends(get_db),
) -> AggregationResponse:
    """Aggregate events for a specific event type."""
    request = AggregationRequest(
        event_type=event_type, period=period, start=start, end=end
    )
    return await aggregate_events(request, db)
