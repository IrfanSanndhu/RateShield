import pytest


@pytest.mark.asyncio
async def test_create_and_list_keys(client):
    payload = {"name": "primary"}
    response = await client.post("/api-keys", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert "raw_key" in data
    assert data["name"] == "primary"

    list_response = await client.get("/api-keys")
    assert list_response.status_code == 200
    keys = list_response.json()
    assert len(keys) >= 1
    assert "raw_key" not in keys[0]
