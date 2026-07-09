# RateShield

RateShield is a portfolio-ready API platform with a React console: user signup/login, API key management, Redis-backed fixed-window rate limiting, Postgres request logging, and analytics.

```
portfolio-rateshield/
├── Dockerfile              # multi-stage: api + web
├── docker-compose.yml      # api, web, postgres, redis
├── client/                 # React (Vite) frontend
└── server/                 # FastAPI backend
```

## Features
- User signup / login with JWT
- Per-user API key create, list, rotate, revoke (hashed with salt + pepper)
- Fixed-window rate limiting via Redis
- Request logging for protected endpoints
- User-scoped analytics (overview, endpoints, rate-limited)
- Single Docker Compose stack for frontend + backend

## Quick Start (Docker — recommended)

1) Copy server env:
```bash
cp server/.env.example server/.env
```

2) Build and run everything:
```bash
docker compose up --build
```

This starts:
- **Web UI** → [http://localhost:3000](http://localhost:3000)
- **API** → [http://localhost:8000](http://localhost:8000)
- **API docs** → [http://localhost:8000/docs](http://localhost:8000/docs)
- Postgres + Redis

Migrations run automatically when the API container starts.

## Local Development (without Docker)

### Backend
```bash
cd server
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Point DATABASE_URL / REDIS_URL at local Postgres + Redis
alembic upgrade head
uvicorn app.main:app --reload
```

### Frontend
```bash
cd client
npm install
cp .env.example .env
npm run dev
```

Open [http://localhost:5173](http://localhost:5173).

## Auth flow
1. `POST /auth/signup` — `{ "name", "email", "password" }` → JWT + user
2. `POST /auth/login` — `{ "email", "password" }` → JWT + user
3. `GET /auth/me` — `Authorization: Bearer <token>`

## API key management (JWT required)
All `/api-keys` routes require `Authorization: Bearer <token>`.

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api-keys` | Create key (`{ "name" }`) — returns `raw_key` once |
| GET | `/api-keys` | List your keys |
| POST | `/api-keys/{id}/revoke` | Revoke a key |
| POST | `/api-keys/{id}/rotate` | Rotate a key (returns new `raw_key` once) |

## Protected endpoints (API key required)
```
GET /protected/hello
GET /protected/heavy
X-API-Key: rs_<uuid>.<token>
```

Rate limit headers: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`.

## Analytics (JWT required)
```
GET /analytics/overview?range=24h
GET /analytics/endpoints?range=24h
GET /analytics/rate-limited?range=24h
```
Ranges: `1h`, `24h`, `7d`. Metrics are scoped to the signed-in user’s keys.

## Console UI
After signup, use the web app to:
- Create / rotate / revoke keys
- Probe protected endpoints in the playground
- View analytics for your traffic

## Tests
From `server/` with Postgres + Redis reachable:
```bash
pytest app/tests
```

## Notes
- API keys are never stored in plaintext (SHA-256 + per-key salt + pepper).
- Passwords are hashed with bcrypt.
- Rate limiting is enforced per API key.
- In Docker, the web container proxies `/api/*` to the API service.
