from typing import Any
from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, Field


class BusinessQuestionRequest(BaseModel):
    question: str = Field(min_length=5, max_length=1000)
    cleaned_dataset_id: UUID | None = None
    conversation_id: UUID | None = None


class InsightFinding(BaseModel):
    dimension: str
    group: str
    metric_value: float
    comparison_value: float
    difference_percent: float | None
    explanation: str


class BusinessQuestionResponse(BaseModel):
    analysis_id: UUID
    conversation_id: UUID
    question: str
    dataset_id: UUID
    analysed_dataset_id: UUID
    filename: str
    selected_version: str
    metric_column: str
    aggregation: str
    rows_analyzed: int
    summary: str
    findings: list[InsightFinding]
    recommendations: list[str]
    chart_data: list[dict[str, Any]]
    limitations: list[str]
    gemini_explanation: str | None = None
    ai_available: bool = False


class AnalysisHistoryItem(BaseModel):
    id: UUID
    conversation_id: UUID
    question: str
    selected_version: str
    summary: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AnalysisConversationItem(AnalysisHistoryItem):
    analysis_data: dict[str, Any]
    gemini_explanation: str | None = None
