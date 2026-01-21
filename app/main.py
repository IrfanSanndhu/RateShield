from fastapi import FastAPI
import redis.asyncio as redis

from app.api.routes_analytics import router as analytics_router
from app.api.routes_keys import router as keys_router
from app.api.routes_protected import router as protected_router
from app.core.config import settings
from app.core.logging import configure_logging
from app.core.middleware import RequestLoggingMiddleware


def create_app() -> FastAPI:
    configure_logging()
    app = FastAPI(title=settings.project_name)

    app.add_middleware(RequestLoggingMiddleware)

    app.include_router(keys_router)
    app.include_router(protected_router)
    app.include_router(analytics_router)

    @app.on_event("startup")
    async def startup() -> None:
        app.state.redis = redis.from_url(settings.redis_url, decode_responses=True)

    @app.on_event("shutdown")
    async def shutdown() -> None:
        await app.state.redis.close()

    return app


app = create_app()
