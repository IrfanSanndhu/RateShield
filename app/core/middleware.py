import hmac
import logging
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings
from app.core.rate_limiter import RateLimitResult, check_rate_limit
from app.core.security import parse_raw_key, verify_api_key
from app.db.models import ApiKey, RequestLog
from app.db import session as db_session
from app.db.session import get_async_session

logger = logging.getLogger(__name__)


async def require_admin(x_admin_token: Optional[str] = Header(default=None)) -> None:
    if not x_admin_token or not hmac.compare_digest(x_admin_token, settings.admin_token):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin token")


@dataclass(frozen=True)
class ApiKeyContext:
    api_key: ApiKey
    rate_limit: RateLimitResult


def build_rate_limit_headers(rate_limit: RateLimitResult) -> dict[str, str]:
    return {
        "X-RateLimit-Limit": str(rate_limit.limit),
        "X-RateLimit-Remaining": str(rate_limit.remaining),
        "X-RateLimit-Reset": str(rate_limit.reset),
    }


async def require_api_key(
    request: Request,
    session: AsyncSession = Depends(get_async_session),
) -> ApiKeyContext:
    request.state.is_protected = True
    request.state.api_key_id = None

    raw_key = request.headers.get("X-API-Key")
    if not raw_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing API key")

    parsed = parse_raw_key(raw_key)
    if not parsed:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")

    key_id, token = parsed
    result = await session.execute(select(ApiKey).where(ApiKey.id == key_id))
    api_key = result.scalar_one_or_none()
    if not api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")

    if not verify_api_key(token, api_key.salt, settings.api_key_pepper, api_key.hashed_key):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")

    request.state.api_key_id = api_key.id

    if not api_key.active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="API key revoked")

    rate_limit = await check_rate_limit(
        request.app.state.redis,
        api_key.id,
        settings.rate_limit_count,
        settings.rate_limit_window_seconds,
    )
    request.state.rate_limit = rate_limit
    if not rate_limit.allowed:
        headers = build_rate_limit_headers(rate_limit)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded",
            headers=headers,
        )

    return ApiKeyContext(api_key=api_key, rate_limit=rate_limit)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        response_ms = int((time.perf_counter() - start) * 1000)

        if getattr(request.state, "is_protected", False):
            await self._log_request(
                request=request,
                status_code=response.status_code,
                response_ms=response_ms,
                api_key_id=getattr(request.state, "api_key_id", None),
            )

        return response

    async def _log_request(
        self,
        request: Request,
        status_code: int,
        response_ms: int,
        api_key_id: Optional[UUID],
    ) -> None:
        log_entry = RequestLog(
            path=request.url.path,
            method=request.method,
            status_code=status_code,
            response_ms=response_ms,
            timestamp=datetime.now(timezone.utc),
            api_key_id=api_key_id,
        )
        try:
            async with db_session.AsyncSessionLocal() as session:
                session.add(log_entry)
                await session.commit()
        except Exception:  # pragma: no cover - logging must be best-effort
            logger.exception("Failed to log request")
