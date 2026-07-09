# RateShield

RateShield is a portfolio-ready FastAPI backend that provides API key management, Redis-backed fixed-window rate limiting, request logging to Postgres, and analytics endpoints.

## Features
- API key management with hashed keys (salt + pepper)
- Fixed-window rate limiting using Redis (10 requests per 10 seconds by default)
- Request logging for protected endpoints
- Analytics endpoints for overview and per-endpoint metrics
- Async SQLAlchemy 2.0 + Alembic migrations
- Docker and docker-compose support

## Quick Start (Docker)
1) Copy env file:
```
cp .env.example .env
```

2) Build and run:
```
docker compose up --build
```

3) Run migrations:
```
docker compose exec api alembic upgrade head
```

API will be available at `http://localhost:8000` and OpenAPI docs at `http://localhost:8000/docs`.
If your Docker install doesn't support the `docker compose` subcommand, use `docker-compose` instead.

## Local Development (No Docker)
1) Create a virtual environment and install dependencies:
```
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2) Set environment variables (example):
```
export DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/rateshield
export REDIS_URL=redis://localhost:6379/0
export API_KEY_PEPPER=change-me-in-prod
export ADMIN_TOKEN=change-me-admin-token
```

3) Run migrations:
```
alembic upgrade head
```

4) Start the API:
```
uvicorn app.main:app --reload
```

## API Key Management
All `/api-keys` endpoints are admin-only and require an `X-Admin-Token` header matching the `ADMIN_TOKEN` environment variable.

### Create a key
```
POST /api-keys
Content-Type: application/json
X-Admin-Token: <ADMIN_TOKEN>

{"name": "primary"}
```
Response (raw key returned once):
```
{
  "id": "<uuid>",
  "name": "primary",
  "active": true,
  "created_at": "2024-01-01T00:00:00Z",
  "revoked_at": null,
  "raw_key": "rs_<uuid>.<token>"
}
```

### List keys
```
GET /api-keys
X-Admin-Token: <ADMIN_TOKEN>
```
Response:
```
[
  {
    "id": "<uuid>",
    "name": "primary",
    "active": true,
    "created_at": "2024-01-01T00:00:00Z",
    "revoked_at": null
  }
]
```

### Revoke a key
```
POST /api-keys/{id}/revoke
X-Admin-Token: <ADMIN_TOKEN>
```

### Rotate a key
```
POST /api-keys/{id}/rotate
X-Admin-Token: <ADMIN_TOKEN>
```
Response:
```
{
  "old_key_id": "<uuid>",
  "new_key_id": "<uuid>",
  "name": "primary",
  "created_at": "2024-01-01T00:00:00Z",
  "raw_key": "rs_<uuid>.<token>"
}
```

## Protected Endpoints
All protected endpoints require `X-API-Key` header.

### Hello
```
GET /protected/hello
X-API-Key: rs_<uuid>.<token>
```

### Heavy
```
GET /protected/heavy
X-API-Key: rs_<uuid>.<token>
```

Rate limit headers are included on successful responses and 429 responses:
- `X-RateLimit-Limit`
- `X-RateLimit-Remaining`
- `X-RateLimit-Reset`

## Analytics
### Overview
```
GET /analytics/overview?range=24h
```
Response:
```
{
  "total_requests": 120,
  "total_errors": 5,
  "total_rate_limited": 2,
  "avg_response_ms": 12.3
}
```

### Per-endpoint
```
GET /analytics/endpoints?range=24h
```

### Rate-limited
```
GET /analytics/rate-limited?range=24h
```

## Postman Workflow (Exact Steps)
1) Create a new request: `POST http://localhost:8000/api-keys`
   - Headers:
     - `X-Admin-Token`: `<ADMIN_TOKEN>`
   - Body -> raw -> JSON:
   ```
   {"name": "postman-key"}
   ```
   - Send and copy `raw_key` from the response.

2) Create a new request: `GET http://localhost:8000/protected/hello`
   - Headers:
     - `X-API-Key`: `<raw_key from step 1>`
   - Send and confirm a 200 response plus rate limit headers.

3) Create a new request: `GET http://localhost:8000/protected/heavy`
   - Headers:
     - `X-API-Key`: `<raw_key from step 1>`
   - Send and confirm a 200 response.

4) Rate limit test:
   - Repeat step 2 more than 10 times within 10 seconds.
   - You should receive a 429 response with rate limit headers.

5) Analytics:
   - `GET http://localhost:8000/analytics/overview?range=24h`
   - `GET http://localhost:8000/analytics/endpoints?range=24h`
   - `GET http://localhost:8000/analytics/rate-limited?range=24h`

## Tests
Tests require Postgres and Redis to be reachable via `DATABASE_URL` and `REDIS_URL`.

Run tests:
```
pytest app/tests
```

## Notes
- API keys are never stored in plaintext. Only SHA-256 hashes with per-key salt and an environment pepper are persisted.
- Rate limiting is enforced per API key.
