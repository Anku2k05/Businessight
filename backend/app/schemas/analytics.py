
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AnalyticsSummary(BaseModel):
    total_rows: int
    total_columns: int
    numeric_columns: int
    categorical_columns: int
    duplicate_rows: int
    missing_cells: int


class AnalyticsResponse(BaseModel):
    original_dataset_id: UUID
    analysed_dataset_id: UUID
    filename: str
    version: str

    summary: AnalyticsSummary
    numeric_statistics: dict[str, dict[str, Any]]
    categorical_statistics: dict[str, dict[str, Any]]
    missing_values: dict[str, int]

    model_config = ConfigDict(from_attributes=True)


class AnalyticsFilter(BaseModel):
    column: str
    operator: Literal[
        "eq", "neq", "gt", "gte", "lt", "lte",
        "contains", "is_null", "not_null"
    ]
    value: Any = None


class AnalyticsQueryRequest(BaseModel):
    group_by: list[str] = Field(min_length=1, max_length=3)
    metric_column: str | None = None

    aggregation: Literal[
        "sum", "mean", "count", "min", "max"
    ] = "sum"

    chart_type: Literal["bar", "pie", "line"] = "bar"

    filters: list[AnalyticsFilter] = Field(default_factory=list)
    limit: int = Field(default=100, ge=1, le=500)


class AnalyticsQueryResponse(BaseModel):
    original_dataset_id: UUID
    analysed_dataset_id: UUID
    version: str
    filtered_rows: int
    group_by: list[str]
    metric_column: str | None
    aggregation: str
    chart_type: str
    results: list[dict[str, Any]]
    chart_data: list[dict[str, Any]]
