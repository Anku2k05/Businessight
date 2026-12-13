
from uuid import UUID

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.auth import get_current_user
from app.models.membership import Membership
from app.models.user import User
from app.core.permissions import check_permission


def require_permission(permission: str):
    def permission_checker(
        membership: Membership = Depends(get_organization_membership),
    ):
        check_permission(membership.role, permission)
        return membership

    return permission_checker

def get_organization_membership(
    organization_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Membership:

    membership = db.scalar(
        select(Membership).where(
            Membership.organization_id == organization_id,
            Membership.user_id == current_user.id,
        )
    )

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )

    return membership
