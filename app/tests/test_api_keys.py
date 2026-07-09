import pytest

from app.core.config import settings

ADMIN_HEADERS = {"X-Admin-Token": settings.admin_token}


@pytest.mark.asyncio
async def test_create_and_list_keys(client):
    payload = {"name": "primary"}
    response = await client.post("/api-keys", json=payload, headers=ADMIN_HEADERS)
    assert response.status_code == 201
    data = response.json()
    assert "raw_key" in data
    assert data["name"] == "primary"

    list_response = await client.get("/api-keys", headers=ADMIN_HEADERS)
    assert list_response.status_code == 200
    keys = list_response.json()
    assert len(keys) >= 1
    assert "raw_key" not in keys[0]


@pytest.mark.asyncio
async def test_create_key_requires_admin_token(client):
    response = await client.post("/api-keys", json={"name": "no-admin"})
    assert response.status_code == 401

    response = await client.post(
        "/api-keys", json={"name": "no-admin"}, headers={"X-Admin-Token": "wrong-token"}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_keys_requires_admin_token(client):
    response = await client.get("/api-keys")
    assert response.status_code == 401
