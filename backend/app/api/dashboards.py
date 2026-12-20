
from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.organization import require_permission
from app.schemas.dashboard import (
    DashboardCreate,
    DashboardUpdate,
    DashboardResponse,
)
from app.services.dashboard import (
    create_dashboard,
    get_organization_dashboards,
    get_dashboard_by_id,
    update_dashboard,
    delete_dashboard,
)


router = APIRouter(
    prefix="/api/v1/organizations/{organization_id}/dashboards",
    tags=["Dashboards"],
)


@router.post(
    "/",
    response_model=DashboardResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_dashboard_endpoint(
    organization_id: UUID,
    data: DashboardCreate,
    db: Session = Depends(get_db),
    membership=Depends(require_permission("run_pipeline")),
):
    return create_dashboard(
        db=db,
        organization_id=organization_id,
        user_id=getattr(membership, "user_id", None),
        data=data,
    )


@router.get(
    "/",
    response_model=list[DashboardResponse],
)
def list_dashboards_endpoint(
    organization_id: UUID,
    db: Session = Depends(get_db),
    membership=Depends(require_permission("view")),
):
    return get_organization_dashboards(
        db=db,
        organization_id=organization_id,
    )


@router.get(
    "/{dashboard_id}",
    response_model=DashboardResponse,
)
def get_dashboard_endpoint(
    organization_id: UUID,
    dashboard_id: UUID,
    db: Session = Depends(get_db),
    membership=Depends(require_permission("view")),
):
    return get_dashboard_by_id(
        db=db,
        organization_id=organization_id,
        dashboard_id=dashboard_id,
    )


@router.patch(
    "/{dashboard_id}",
    response_model=DashboardResponse,
)
def update_dashboard_endpoint(
    organization_id: UUID,
    dashboard_id: UUID,
    data: DashboardUpdate,
    db: Session = Depends(get_db),
    membership=Depends(require_permission("run_pipeline")),
):
    return update_dashboard(
        db=db,
        organization_id=organization_id,
        dashboard_id=dashboard_id,
        data=data,
    )


@router.delete(
    "/{dashboard_id}",
)
def delete_dashboard_endpoint(
    organization_id: UUID,
    dashboard_id: UUID,
    db: Session = Depends(get_db),
    membership=Depends(require_permission("manage_settings")),
):
    return delete_dashboard(
        db=db,
        organization_id=organization_id,
        dashboard_id=dashboard_id,
    )
