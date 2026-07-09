from uuid import UUID

from pydantic import BaseModel


class AnalyticsOverview(BaseModel):
    total_requests: int
    total_errors: int
    total_rate_limited: int
    avg_response_ms: float


class EndpointStats(BaseModel):
    path: str
    count: int
    error_count: int
    avg_response_ms: float


class RateLimitedStats(BaseModel):
    api_key_id: UUID | None
    api_key_name: str | None
    count: int
