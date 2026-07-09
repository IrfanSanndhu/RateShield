from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import require_user
from app.db.models import ApiKey, RequestLog, User
from app.db.session import get_async_session
from app.schemas.analytics import AnalyticsOverview, EndpointStats, RateLimitedStats

router = APIRouter(prefix="/analytics", tags=["analytics"], dependencies=[Depends(require_user)])


def parse_range(range_value: str) -> timedelta:
    options = {"1h": timedelta(hours=1), "24h": timedelta(hours=24), "7d": timedelta(days=7)}
    if range_value not in options:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid range. Use 1h, 24h, or 7d.",
        )
    return options[range_value]


async def user_key_ids(session: AsyncSession, user: User) -> list:
    result = await session.execute(select(ApiKey.id).where(ApiKey.user_id == user.id))
    return list(result.scalars().all())


@router.get("/overview", response_model=AnalyticsOverview)
async def analytics_overview(
    range_value: str = Query("24h", alias="range"),
    user: User = Depends(require_user),
    session: AsyncSession = Depends(get_async_session),
) -> AnalyticsOverview:
    window = parse_range(range_value)
    since = datetime.now(timezone.utc) - window
    key_ids = await user_key_ids(session, user)

    if not key_ids:
        return AnalyticsOverview(
            total_requests=0,
            total_errors=0,
            total_rate_limited=0,
            avg_response_ms=0.0,
        )

    stmt = select(
        func.count().label("total_requests"),
        func.coalesce(
            func.sum(case((RequestLog.status_code >= 400, 1), else_=0)), 0
        ).label("total_errors"),
        func.coalesce(
            func.sum(case((RequestLog.status_code == 429, 1), else_=0)), 0
        ).label("total_rate_limited"),
        func.coalesce(func.avg(RequestLog.response_ms), 0).label("avg_response_ms"),
    ).where(RequestLog.timestamp >= since, RequestLog.api_key_id.in_(key_ids))

    result = await session.execute(stmt)
    row = result.one()
    return AnalyticsOverview(
        total_requests=row.total_requests,
        total_errors=row.total_errors,
        total_rate_limited=row.total_rate_limited,
        avg_response_ms=float(row.avg_response_ms or 0),
    )


@router.get("/endpoints", response_model=list[EndpointStats])
async def analytics_endpoints(
    range_value: str = Query("24h", alias="range"),
    user: User = Depends(require_user),
    session: AsyncSession = Depends(get_async_session),
) -> list[EndpointStats]:
    window = parse_range(range_value)
    since = datetime.now(timezone.utc) - window
    key_ids = await user_key_ids(session, user)
    if not key_ids:
        return []

    stmt = (
        select(
            RequestLog.path.label("path"),
            func.count().label("count"),
            func.coalesce(
                func.sum(case((RequestLog.status_code >= 400, 1), else_=0)), 0
            ).label("error_count"),
            func.coalesce(func.avg(RequestLog.response_ms), 0).label("avg_response_ms"),
        )
        .where(RequestLog.timestamp >= since, RequestLog.api_key_id.in_(key_ids))
        .group_by(RequestLog.path)
        .order_by(func.count().desc())
    )

    result = await session.execute(stmt)
    return [
        EndpointStats(
            path=row.path,
            count=row.count,
            error_count=row.error_count,
            avg_response_ms=float(row.avg_response_ms or 0),
        )
        for row in result
    ]


@router.get("/rate-limited", response_model=list[RateLimitedStats])
async def analytics_rate_limited(
    range_value: str = Query("24h", alias="range"),
    user: User = Depends(require_user),
    session: AsyncSession = Depends(get_async_session),
) -> list[RateLimitedStats]:
    window = parse_range(range_value)
    since = datetime.now(timezone.utc) - window
    key_ids = await user_key_ids(session, user)
    if not key_ids:
        return []

    stmt = (
        select(
            RequestLog.api_key_id.label("api_key_id"),
            ApiKey.name.label("api_key_name"),
            func.count().label("count"),
        )
        .join(ApiKey, ApiKey.id == RequestLog.api_key_id, isouter=True)
        .where(
            RequestLog.timestamp >= since,
            RequestLog.status_code == 429,
            RequestLog.api_key_id.in_(key_ids),
        )
        .group_by(RequestLog.api_key_id, ApiKey.name)
        .order_by(func.count().desc())
    )

    result = await session.execute(stmt)
    return [
        RateLimitedStats(
            api_key_id=row.api_key_id,
            api_key_name=row.api_key_name,
            count=row.count,
        )
        for row in result
    ]
