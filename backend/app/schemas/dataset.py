
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DatasetResponse(BaseModel):
    id: UUID
    organization_id: UUID
    uploaded_by_id: UUID | None
    original_filename: str
    file_format: str
    file_size: int
    row_count: int | None
    column_count: int | None
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
