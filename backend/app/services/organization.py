
import re
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.organization import Organization
from app.models.membership import Membership
from app.models.user import User
from app.schemas.organization import OrganizationCreate


def create_organization(
    db: Session,
    organization_data: OrganizationCreate,
    current_user: User,
) -> Organization:

    base_slug = re.sub(
        r"[^a-z0-9]+",
        "-",
        organization_data.name.lower()
    ).strip("-")

    slug = f"{base_slug}-{uuid.uuid4().hex[:8]}"

    organization = Organization(
        name=organization_data.name,
        slug=slug,
    )

    try:
        db.add(organization)
        db.flush()

        membership = Membership(
            user_id=current_user.id,
            organization_id=organization.id,
            role="owner",
        )

        db.add(membership)
        db.commit()
        db.refresh(organization)

    except Exception:
        db.rollback()
        raise

    return organization
def add_organization_member(
    db: Session,
    organization_id: uuid.UUID,
    user_id: uuid.UUID,
    role: str,
    actor_role: str,
):
    allowed_roles = {
        "owner": ["admin", "analyst", "viewer"],
        "admin": ["analyst", "viewer"],
    }

    if role not in allowed_roles.get(actor_role, []):
        raise HTTPException(
            status_code=403,
            detail="You cannot assign this role"
        )

    organization = db.get(Organization, organization_id)
    user = db.get(User, user_id)

    if not organization:
        raise HTTPException(
            status_code=404,
            detail="Organization not found"
        )

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    existing = db.query(Membership).filter_by(
        organization_id=organization_id,
        user_id=user_id,
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="User is already a member"
        )

    membership = Membership(
        organization_id=organization_id,
        user_id=user_id,
        role=role,
    )

    db.add(membership)
    db.commit()
    db.refresh(membership)

    return membership

def get_user_organizations(
    db: Session,
    current_user: User,
):
    return (
        db.query(Organization)
        .join(Membership, Membership.organization_id == Organization.id)
        .filter(Membership.user_id == current_user.id)
        .order_by(Organization.name)
        .all()
    )