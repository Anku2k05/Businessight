
from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DashboardCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = None
    config: dict[str, Any] = Field(default_factory=dict)


class DashboardUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = None
    config: dict[str, Any] | None = None


class DashboardResponse(BaseModel):
    id: UUID
    organization_id: UUID
    created_by_id: UUID | None
    name: str
    description: str | None
    config: dict[str, Any]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
