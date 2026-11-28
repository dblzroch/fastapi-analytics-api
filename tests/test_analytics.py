"""Tests for fastapi-analytics-api analytics service."""

from collections.abc import AsyncGenerator

import pytest
from analytics.main import app
from httpx import ASGITransport, AsyncClient


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Create an async HTTP client for testing."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as ac:
        yield ac


# ------------------------------------------------------------------
# Health
# ------------------------------------------------------------------
@pytest.mark.asyncio
async def test_health(client: AsyncClient) -> None:
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


# ------------------------------------------------------------------
# API Keys
# ------------------------------------------------------------------
@pytest.mark.asyncio
async def test_create_api_key(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/v1/keys",
        json={"name": "test-key", "rate_limit": 50},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["name"] == "test-key"
    assert data["rate_limit"] == 50
    assert data["active"] is True
    assert "key" in data


@pytest.mark.asyncio
async def test_list_api_keys(client: AsyncClient) -> None:
    await client.post(
        "/api/v1/keys",
        json={"name": "key-a", "rate_limit": 10},
    )
    await client.post(
        "/api/v1/keys",
        json={"name": "key-b", "rate_limit": 20},
    )
    resp = await client.get("/api/v1/keys")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


@pytest.mark.asyncio
async def test_get_api_key(client: AsyncClient) -> None:
    create_resp = await client.post(
        "/api/v1/keys",
        json={"name": "get-key", "rate_limit": 30},
    )
    key_id = create_resp.json()["id"]

    resp = await client.get(f"/api/v1/keys/{key_id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == key_id


@pytest.mark.asyncio
async def test_get_api_key_not_found(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/keys/99999")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_update_api_key(client: AsyncClient) -> None:
    create_resp = await client.post(
        "/api/v1/keys",
        json={"name": "update-key", "rate_limit": 30},
    )
    key_id = create_resp.json()["id"]

    resp = await client.patch(
        f"/api/v1/keys/{key_id}",
        params={"active": "false", "rate_limit": 200},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["active"] is False
    assert data["rate_limit"] == 200


@pytest.mark.asyncio
async def test_delete_api_key(client: AsyncClient) -> None:
    create_resp = await client.post(
        "/api/v1/keys",
        json={"name": "del-key", "rate_limit": 30},
    )
    key_id = create_resp.json()["id"]

    resp = await client.delete(f"/api/v1/keys/{key_id}")
    assert resp.status_code == 200

    resp = await client.get(f"/api/v1/keys/{key_id}")
    assert resp.status_code == 404


# ------------------------------------------------------------------
# Rate limit info
# ------------------------------------------------------------------
@pytest.mark.asyncio
async def test_get_rate_limit_info(client: AsyncClient) -> None:
    create_resp = await client.post(
        "/api/v1/keys",
        json={"name": "rl-key", "rate_limit": 100},
    )
    key_id = create_resp.json()["id"]
    api_key_value = create_resp.json()["key"]

    resp = await client.get(f"/api/v1/keys/{key_id}/rate-limit")
    assert resp.status_code == 200
    data = resp.json()
    assert data["api_key"] == api_key_value
    assert data["requests_remaining"] <= 100


# ------------------------------------------------------------------
# Events
# ------------------------------------------------------------------
@pytest.mark.asyncio
async def test_ingest_event(client: AsyncClient) -> None:
    key_resp = await client.post(
        "/api/v1/keys",
        json={"name": "evt-key", "rate_limit": 100},
    )
    api_key = key_resp.json()["key"]

    resp = await client.post(
        "/api/v1/events",
        params={"api_key": api_key},
        json={
            "event_type": "page_view",
            "payload": {"page": "/home", "referrer": "google"},
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["event_type"] == "page_view"
    assert data["api_key_id"] == key_resp.json()["id"]


@pytest.mark.asyncio
async def test_ingest_event_invalid_key(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/v1/events",
        params={"api_key": "invalid-key"},
        json={"event_type": "click", "payload": {}},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_list_events(client: AsyncClient) -> None:
    key_resp = await client.post(
        "/api/v1/keys",
        json={"name": "evt-key-2", "rate_limit": 100},
    )
    api_key = key_resp.json()["key"]

    await client.post(
        "/api/v1/events",
        params={"api_key": api_key},
        json={"event_type": "click", "payload": {}},
    )
    await client.post(
        "/api/v1/events",
        params={"api_key": api_key},
        json={"event_type": "page_view", "payload": {}},
    )
    resp = await client.get("/api/v1/events")
    assert resp.status_code == 200
    assert len(resp.json()) == 2


@pytest.mark.asyncio
async def test_list_events_filter_by_type(client: AsyncClient) -> None:
    key_resp = await client.post(
        "/api/v1/keys",
        json={"name": "evt-key-3", "rate_limit": 100},
    )
    api_key = key_resp.json()["key"]

    await client.post(
        "/api/v1/events",
        params={"api_key": api_key},
        json={"event_type": "click", "payload": {}},
    )
    await client.post(
        "/api/v1/events",
        params={"api_key": api_key},
        json={"event_type": "page_view", "payload": {}},
    )
    resp = await client.get("/api/v1/events", params={"event_type": "click"})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["event_type"] == "click"


@pytest.mark.asyncio
async def test_get_event(client: AsyncClient) -> None:
    key_resp = await client.post(
        "/api/v1/keys",
        json={"name": "evt-key-4", "rate_limit": 100},
    )
    api_key = key_resp.json()["key"]

    create_resp = await client.post(
        "/api/v1/events",
        params={"api_key": api_key},
        json={"event_type": "get-test", "payload": {}},
    )
    event_id = create_resp.json()["id"]

    resp = await client.get(f"/api/v1/events/{event_id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == event_id


@pytest.mark.asyncio
async def test_get_event_not_found(client: AsyncClient) -> None:
    resp = await client.get("/api/v1/events/99999")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_event(client: AsyncClient) -> None:
    key_resp = await client.post(
        "/api/v1/keys",
        json={"name": "evt-key-5", "rate_limit": 100},
    )
    api_key = key_resp.json()["key"]

    create_resp = await client.post(
        "/api/v1/events",
        params={"api_key": api_key},
        json={"event_type": "del-test", "payload": {}},
    )
    event_id = create_resp.json()["id"]

    resp = await client.delete(f"/api/v1/events/{event_id}")
    assert resp.status_code == 200

    resp = await client.get(f"/api/v1/events/{event_id}")
    assert resp.status_code == 404


# ------------------------------------------------------------------
# Aggregations
# ------------------------------------------------------------------
@pytest.mark.asyncio
async def test_aggregate_events(client: AsyncClient) -> None:
    key_resp = await client.post(
        "/api/v1/keys",
        json={"name": "agg-key", "rate_limit": 100},
    )
    api_key = key_resp.json()["key"]

    await client.post(
        "/api/v1/events",
        params={"api_key": api_key},
        json={"event_type": "agg-test", "payload": {}},
    )
    await client.post(
        "/api/v1/events",
        params={"api_key": api_key},
        json={"event_type": "agg-test", "payload": {}},
    )

    resp = await client.post(
        "/api/v1/aggregations",
        json={"event_type": "agg-test", "period": "hour"},
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["event_type"] == "agg-test"
    assert data["period"] == "hour"
    assert len(data["data"]) >= 1
    assert data["data"][0]["count"] >= 2


@pytest.mark.asyncio
async def test_aggregate_events_no_data(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/v1/aggregations",
        json={"event_type": "nonexistent", "period": "hour"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["data"] == []


@pytest.mark.asyncio
async def test_aggregate_by_type_endpoint(client: AsyncClient) -> None:
    key_resp = await client.post(
        "/api/v1/keys",
        json={"name": "agg-type-key", "rate_limit": 100},
    )
    api_key = key_resp.json()["key"]

    await client.post(
        "/api/v1/events",
        params={"api_key": api_key},
        json={"event_type": "type-test", "payload": {}},
    )

    resp = await client.get("/api/v1/aggregations/type-test?period=hour")
    assert resp.status_code == 200
    data = resp.json()
    assert data["event_type"] == "type-test"
