"""Main API router assembly."""

from fastapi import APIRouter

from analytics.routes.aggregations import router as aggregations_router
from analytics.routes.events import router as events_router
from analytics.routes.keys import router as keys_router

api_router = APIRouter()

api_router.include_router(events_router, prefix="/events", tags=["events"])
api_router.include_router(
    aggregations_router, prefix="/aggregations", tags=["aggregations"]
)
api_router.include_router(keys_router, prefix="/keys", tags=["keys"])
