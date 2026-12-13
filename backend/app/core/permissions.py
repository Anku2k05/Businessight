
from fastapi import HTTPException, status

ROLE_PERMISSIONS = {
    "owner": ["view", "upload", "run_pipeline", "manage_members", "manage_settings", "delete_organization"],
    "admin": ["view", "upload", "run_pipeline", "manage_members", "manage_settings"],
    "analyst": ["view", "upload", "run_pipeline"],
    "viewer": ["view"],
}


def check_permission(role: str, permission: str):
    if permission not in ROLE_PERMISSIONS.get(role, []):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to perform this action"
        )
