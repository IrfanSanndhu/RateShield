import pytest


@pytest.mark.asyncio
async def test_create_and_list_keys(client, auth_headers):
    payload = {"name": "primary"}
    response = await client.post("/api-keys", json=payload, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    assert "raw_key" in data
    assert data["name"] == "primary"

    list_response = await client.get("/api-keys", headers=auth_headers)
    assert list_response.status_code == 200
    keys = list_response.json()
    assert len(keys) >= 1
    assert "raw_key" not in keys[0]


@pytest.mark.asyncio
async def test_create_key_requires_auth(client):
    response = await client.post("/api-keys", json={"name": "no-auth"})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_keys_requires_auth(client):
    response = await client.get("/api-keys")
    assert response.status_code == 401
