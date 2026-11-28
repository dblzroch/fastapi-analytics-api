# fastapi-analytics-api

Event ingestion and analytics API with aggregations, caching, and per-API-key rate limiting.

[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg)](https://fastapi.tiangolo.com/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-d7314f.svg)](https://www.sqlalchemy.org/)
[![Alembic](https://img.shields.io/badge/Alembic-1.13-5c4a4e.svg)](https://alembic.sqlalchemy.org/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![mypy strict](https://img.shields.io/badge/mypy-strict-blue.svg)](http://mypy.readthedocs.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Features

- Ingest analytics events with per-API-key rate limiting
- List events with filters (event type, API key, time range)
- Aggregate event counts by hour or day with in-memory caching
- API key CRUD with rate limit configuration
- Rate limit info endpoint (remaining requests, reset time)
- Async SQLAlchemy 2.0 + Alembic migrations
- Pydantic v2 schemas
- 100% typed, mypy strict, ruff lint + format
- pytest with coverage gate

## Quickstart

```bash
# Clone
git clone https://github.com/dblzroch/fastapi-analytics-api.git
cd fastapi-analytics-api

# Install deps
uv sync --dev

# Copy env example
cp .env.example .env
# Edit .env with your own SECRET_KEY

# Run migrations
uv run alembic upgrade head

# Start server
uv run uvicorn analytics.main:app --reload

# Run tests
uv run pytest
```

## API Endpoints

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/api/v1/events` | Ingest an event (rate limited) | API key |
| GET | `/api/v1/events` | List events (filtered) | API key |
| GET | `/api/v1/events/{id}` | Get an event | API key |
| DELETE | `/api/v1/events/{id}` | Delete an event | API key |
| POST | `/api/v1/aggregations` | Aggregate events by period | API key |
| GET | `/api/v1/aggregations/{event_type}` | Aggregate by event type | API key |
| POST | `/api/v1/keys` | Create an API key | None |
| GET | `/api/v1/keys` | List API keys | None |
| GET | `/api/v1/keys/{id}` | Get an API key | None |
| PATCH | `/api/v1/keys/{id}` | Update an API key | None |
| DELETE | `/api/v1/keys/{id}` | Delete an API key | None |
| GET | `/api/v1/keys/{id}/rate-limit` | Get rate limit info | None |
| GET | `/health` | Health check | None |

## Tech Stack

- **Framework:** FastAPI
- **Database:** SQLAlchemy 2.0 (async) + Alembic
- **Caching:** In-memory with TTL
- **Rate limiting:** In-memory sliding window
- **Validation:** Pydantic v2
- **Testing:** pytest, httpx, coverage
- **Lint/Format:** ruff
- **Types:** mypy strict

## Project Standards

- Python 3.12+
- `uv` with `[dependency-groups]` (PEP 735)
- `ruff check` + `ruff format`
- `mypy strict`
- `pytest` with coverage ≥ 60%
- CI on GitHub Actions
- `.env.example` committed, never `.env`
- Conventional Commits
- README in English
- MIT License, 2026, Diego (dblzroch)

## License

MIT License — see [LICENSE](LICENSE).
