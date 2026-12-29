from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.organization import require_permission
from app.schemas.business_insights import (
    BusinessQuestionRequest,
    BusinessQuestionResponse,
    AnalysisHistoryItem,
    AnalysisConversationItem,
)
from app.services.business_insights import (
    analyze_business_question,
    list_analysis_history,
    get_analysis_conversation,
)

router = APIRouter(
    prefix="/api/v1/organizations/{organization_id}/datasets",
    tags=["Business Insights"],
)


@router.post("/{dataset_id}/business-question", response_model=BusinessQuestionResponse)
def ask_business_question(
    organization_id: UUID,
    dataset_id: UUID,
    request: BusinessQuestionRequest,
    db: Session = Depends(get_db),
    membership=Depends(require_permission("view")),
):
    return analyze_business_question(
        db=db,
        organization_id=organization_id,
        dataset_id=dataset_id,
        question=request.question,
        cleaned_dataset_id=request.cleaned_dataset_id,
        conversation_id=request.conversation_id,
        created_by_id=getattr(membership, "user_id", None),
    )


@router.get("/{dataset_id}/business-insights/history",
            response_model=list[AnalysisHistoryItem])
def business_insight_history(
    organization_id: UUID,
    dataset_id: UUID,
    db: Session = Depends(get_db),
    membership=Depends(require_permission("view")),
):
    return list_analysis_history(db, organization_id, dataset_id)


@router.get("/{dataset_id}/business-insights/conversations/{conversation_id}",
            response_model=list[AnalysisConversationItem])
def business_insight_conversation(
    organization_id: UUID,
    dataset_id: UUID,
    conversation_id: UUID,
    db: Session = Depends(get_db),
    membership=Depends(require_permission("view")),
):
    return get_analysis_conversation(db, organization_id, dataset_id, conversation_id)
