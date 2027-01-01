
import pytest
from fastapi import HTTPException

from app.core.permissions import check_permission


@pytest.mark.parametrize(
    "role, permission",
    [
        ("owner", "view"),
        ("owner", "upload"),
        ("owner", "run_pipeline"),
        ("owner", "manage_members"),
        ("owner", "manage_settings"),
        ("owner", "delete_organization"),

        ("admin", "view"),
        ("admin", "upload"),
        ("admin", "run_pipeline"),
        ("admin", "manage_members"),
        ("admin", "manage_settings"),

        ("analyst", "view"),
        ("analyst", "upload"),
        ("analyst", "run_pipeline"),

        ("viewer", "view"),
    ],
)
def test_allowed_permissions(role, permission):
    check_permission(role, permission)


@pytest.mark.parametrize(
    "role, permission",
    [
        ("viewer", "upload"),
        ("viewer", "run_pipeline"),
        ("viewer", "manage_members"),
        ("viewer", "manage_settings"),
        ("analyst", "manage_members"),
        ("analyst", "manage_settings"),
        ("admin", "delete_organization"),
        ("unknown", "view"),
    ],
)
def test_forbidden_permissions(role, permission):
    with pytest.raises(HTTPException) as exc_info:
        check_permission(role, permission)

    assert exc_info.value.status_code == 403
    assert exc_info.value.detail == (
        "You do not have permission to perform this action"
    )
