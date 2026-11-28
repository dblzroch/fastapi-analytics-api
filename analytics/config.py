"""Application settings."""

from datetime import UTC, datetime, timedelta

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    DATABASE_URL: str = "sqlite+aiosqlite:///./analytics.db"
    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    CACHE_TTL_SECONDS: int = 300
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    model_config = {"env_file": ".env"}


settings = Settings()

# In-memory rate limiter shared across routes: api_key -> list of request timestamps
_rate_limiter: dict[str, list[datetime]] = {}


def _check_rate_limit(api_key: str, limit: int, window_seconds: int) -> bool:
    """Return True if the request is within the rate limit."""
    now = datetime.now(UTC)
    window_start = now - timedelta(seconds=window_seconds)
    timestamps = _rate_limiter.get(api_key, [])
    timestamps = [t for t in timestamps if t > window_start]
    if len(timestamps) >= limit:
        return False
    timestamps.append(now)
    _rate_limiter[api_key] = timestamps
    return True


def _get_rate_limit_info(
    api_key: str, limit: int, window_seconds: int
) -> tuple[int, datetime]:
    """Return (requests_remaining, reset_at) for an API key."""
    now = datetime.now(UTC)
    window_start = now - timedelta(seconds=window_seconds)
    timestamps = [t for t in _rate_limiter.get(api_key, []) if t > window_start]
    requests_remaining = max(0, limit - len(timestamps))
    reset_at = now + timedelta(seconds=window_seconds)
    return requests_remaining, reset_at
