import os

import pytest
import redis.asyncio as redis
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine


os.environ.setdefault("DATABASE_URL", os.getenv("TEST_DATABASE_URL", ""))
os.environ.setdefault("REDIS_URL", os.getenv("TEST_REDIS_URL", ""))
os.environ.setdefault("API_KEY_PEPPER", "test-pepper")
os.environ.setdefault("JWT_SECRET", "test-jwt-secret")

from app.core.config import settings  # noqa: E402
from app.db import session as db_session  # noqa: E402
from app.db.models import Base  # noqa: E402
from app.main import create_app  # noqa: E402


async def _can_connect_db(database_url: str) -> bool:
    try:
        engine = create_async_engine(database_url)
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        await engine.dispose()
        return True
    except Exception:
        return False


async def _can_connect_redis(redis_url: str) -> bool:
    try:
        client = redis.from_url(redis_url, decode_responses=True)
        await client.ping()
        await client.close()
        return True
    except Exception:
        return False


@pytest.fixture(scope="session", autouse=True)
async def _ensure_services():
    if not settings.database_url or not settings.redis_url:
        pytest.skip("DATABASE_URL and REDIS_URL must be set for tests")
    if not await _can_connect_db(settings.database_url):
        pytest.skip("Database is not reachable")
    if not await _can_connect_redis(settings.redis_url):
        pytest.skip("Redis is not reachable")


@pytest.fixture(scope="session", autouse=True)
async def _init_db():
    db_session.engine = create_async_engine(settings.database_url, echo=False)
    db_session.AsyncSessionLocal = async_sessionmaker(db_session.engine, expire_on_commit=False)
    async with db_session.engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield


@pytest.fixture(scope="session")
def app():
    return create_app()


@pytest.fixture
async def client(app):
    transport = ASGITransport(app=app, lifespan="on")
    async with AsyncClient(transport=transport, base_url="http://test") as async_client:
        yield async_client


@pytest.fixture
async def auth_headers(client):
    email = f"user-{os.urandom(4).hex()}@example.com"
    response = await client.post(
        "/auth/signup",
        json={"name": "Test User", "email": email, "password": "password123"},
    )
    assert response.status_code == 201
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
