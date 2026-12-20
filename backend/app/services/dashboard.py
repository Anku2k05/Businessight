
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.dashboard import Dashboard
from app.schemas.dashboard import DashboardCreate, DashboardUpdate


def create_dashboard(
    db: Session,
    organization_id: UUID,
    user_id: UUID | None,
    data: DashboardCreate,
):
    dashboard = Dashboard(
        organization_id=organization_id,
        created_by_id=user_id,
        name=data.name,
        description=data.description,
        config=data.config,
    )

    db.add(dashboard)
    db.commit()
    db.refresh(dashboard)

    return dashboard


def get_organization_dashboards(
    db: Session,
    organization_id: UUID,
):
    statement = (
        select(Dashboard)
        .where(Dashboard.organization_id == organization_id)
        .order_by(Dashboard.created_at.desc())
    )

    return list(db.scalars(statement).all())


def get_dashboard_by_id(
    db: Session,
    organization_id: UUID,
    dashboard_id: UUID,
):
    dashboard = db.scalar(
        select(Dashboard).where(
            Dashboard.id == dashboard_id,
            Dashboard.organization_id == organization_id,
        )
    )

    if not dashboard:
        raise HTTPException(
            status_code=404,
            detail="Dashboard not found.",
        )

    return dashboard


def update_dashboard(
    db: Session,
    organization_id: UUID,
    dashboard_id: UUID,
    data: DashboardUpdate,
):
    dashboard = get_dashboard_by_id(
        db,
        organization_id,
        dashboard_id,
    )

    updates = data.model_dump(exclude_unset=True)

    for field, value in updates.items():
        setattr(dashboard, field, value)

    db.commit()
    db.refresh(dashboard)

    return dashboard


def delete_dashboard(
    db: Session,
    organization_id: UUID,
    dashboard_id: UUID,
):
    dashboard = get_dashboard_by_id(
        db,
        organization_id,
        dashboard_id,
    )

    db.delete(dashboard)
    db.commit()

    return {"message": "Dashboard deleted successfully."}
