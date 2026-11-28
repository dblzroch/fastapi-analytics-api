"""Analytics API application entrypoint."""

from fastapi import FastAPI

from analytics.api import api_router

app = FastAPI(
    title="Analytics API",
    description=(
        "Event ingestion and analytics API with aggregations, "
        "caching, and per-API-key rate limiting"
    ),
    version="0.1.0",
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/health")
async def health() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok"}
