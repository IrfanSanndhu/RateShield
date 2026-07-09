import pytest

from app.core.config import settings

ADMIN_HEADERS = {"X-Admin-Token": settings.admin_token}


async def _create_key(client, name="test"):
    response = await client.post("/api-keys", json={"name": name}, headers=ADMIN_HEADERS)
    assert response.status_code == 201
    return response.json()


@pytest.mark.asyncio
async def test_missing_key_returns_401(client):
    response = await client.get("/protected/hello")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_invalid_key_returns_401(client):
    response = await client.get("/protected/hello", headers={"X-API-Key": "bad-key"})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_revoked_key_returns_403(client):
    key = await _create_key(client, name="revoked")
    revoke = await client.post(f"/api-keys/{key['id']}/revoke", headers=ADMIN_HEADERS)
    assert revoke.status_code == 200
    response = await client.get("/protected/hello", headers={"X-API-Key": key["raw_key"]})
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_rate_limit_enforced(client):
    key = await _create_key(client, name="rate")
    headers = {"X-API-Key": key["raw_key"]}
    last_response = None
    for _ in range(11):
        last_response = await client.get("/protected/hello", headers=headers)
    assert last_response is not None
    assert last_response.status_code == 429
    assert "X-RateLimit-Limit" in last_response.headers
    assert "X-RateLimit-Remaining" in last_response.headers
    assert "X-RateLimit-Reset" in last_response.headers
