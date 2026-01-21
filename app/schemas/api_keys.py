from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ApiKeyCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)


class ApiKeyRead(BaseModel):
    id: UUID
    name: str
    active: bool
    created_at: datetime
    revoked_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class ApiKeyCreateResponse(ApiKeyRead):
    raw_key: str


class ApiKeyRotateResponse(BaseModel):
    old_key_id: UUID
    new_key_id: UUID
    name: str
    created_at: datetime
    raw_key: str
