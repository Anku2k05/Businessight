from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class CleaningReviewRequest(BaseModel):
    decision: str


class CleaningRecommendationResponse(BaseModel):
    id: UUID
    dataset_id: UUID
    column_name: str | None
    issue_type: str
    action: str
    description: str
    issue_count: int
    parameters: dict
    status: str
    reviewed_by_id: UUID | None
    reviewed_at: datetime | None
    applied_at: datetime | None

    model_config = ConfigDict(from_attributes=True)

    