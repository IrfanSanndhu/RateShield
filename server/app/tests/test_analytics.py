import pytest


@pytest.mark.asyncio
async def test_analytics_overview(client, auth_headers):
    response = await client.post("/api-keys", json={"name": "analytics"}, headers=auth_headers)
    assert response.status_code == 201
    raw_key = response.json()["raw_key"]

    headers = {"X-API-Key": raw_key}
    await client.get("/protected/hello", headers=headers)
    await client.get("/protected/hello", headers=headers)

    overview = await client.get("/analytics/overview", params={"range": "24h"}, headers=auth_headers)
    assert overview.status_code == 200
    data = overview.json()
    assert data["total_requests"] >= 2
