
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.organization import require_permission
from app.schemas.analytics import (
    AnalyticsResponse,
    AnalyticsQueryRequest,
    AnalyticsQueryResponse,
)
from app.services.analytics import (
    get_dataset_analytics,
    query_dataset_analytics,
)


router = APIRouter(
    prefix="/api/v1/organizations/{organization_id}/datasets",
    tags=["Analytics"],
)


@router.get(
    "/{dataset_id}/analytics",
    response_model=AnalyticsResponse,
)
def dataset_analytics(
    organization_id: UUID,
    dataset_id: UUID,
    cleaned_dataset_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    membership=Depends(require_permission("view")),
):
    return get_dataset_analytics(
        db=db,
        organization_id=organization_id,
        dataset_id=dataset_id,
        cleaned_dataset_id=cleaned_dataset_id,
    )


@router.post(
    "/{dataset_id}/analytics/query",
    response_model=AnalyticsQueryResponse,
)
def dataset_analytics_query(
    organization_id: UUID,
    dataset_id: UUID,
    request: AnalyticsQueryRequest,
    cleaned_dataset_id: UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    membership=Depends(require_permission("view")),
):
    return query_dataset_analytics(
        db=db,
        organization_id=organization_id,
        dataset_id=dataset_id,
        request=request,
        cleaned_dataset_id=cleaned_dataset_id,
    )
