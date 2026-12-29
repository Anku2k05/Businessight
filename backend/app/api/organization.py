
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.organization import OrganizationCreate, OrganizationResponse
from app.services.organization import create_organization
from uuid import UUID
from app.services.organization import add_organization_member
from fastapi import Depends
from app.dependencies.organization import get_organization_membership
from app.models.membership import Membership
from app.services.organization import get_user_organizations
from app.dependencies.organization import (
    get_organization_membership,
    require_permission,
)

router = APIRouter(
    prefix="/api/v1/organizations",
    tags=["Organizations"]
)
@router.get("/", response_model=list[OrganizationResponse])
def list_organizations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_user_organizations(db, current_user)

@router.post(
    "/",
    response_model=OrganizationResponse,
    status_code=status.HTTP_201_CREATED
)
def create_organization_endpoint(
    organization_data: OrganizationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_organization(db, organization_data, current_user)
@router.get("/{organization_id}/membership")
def get_membership(
    organization_id: UUID,
    membership: Membership = Depends(get_organization_membership),
):
    return {
        "organization_id": str(membership.organization_id),
        "user_id": str(membership.user_id),
        "role": membership.role,
    }
@router.post("/{organization_id}/test-upload-permission")
def test_upload_permission(
    membership: Membership = Depends(require_permission("upload")),
):
    return {
        "message": "Upload permission granted",
        "role": membership.role,
        "organization_id": str(membership.organization_id),
    }

@router.post("/{organization_id}/members")
def add_member(
    organization_id: UUID,
    user_id: UUID,
    role: str,
    db: Session = Depends(get_db),
    membership: Membership = Depends(require_permission("manage_members")),
):
    return add_organization_member(
    db=db,
    organization_id=organization_id,
    user_id=user_id,
    role=role,
    actor_role=membership.role,
)