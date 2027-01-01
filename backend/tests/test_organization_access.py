
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.dependencies.organization import get_organization_membership


class FakeDB:
    def __init__(self, result):
        self.result = result
        self.statement = None

    def scalar(self, statement):
        self.statement = statement
        return self.result


def test_user_can_access_own_organization():
    organization_id = uuid4()
    user_id = uuid4()

    user = SimpleNamespace(id=user_id)

    membership = SimpleNamespace(
        id=uuid4(),
        organization_id=organization_id,
        user_id=user_id,
        role="analyst",
    )

    db = FakeDB(membership)

    result = get_organization_membership(
        organization_id=organization_id,
        db=db,
        current_user=user,
    )

    assert result == membership
    assert result.organization_id == organization_id
    assert result.user_id == user_id


def test_user_cannot_access_another_organization():
    organization_id = uuid4()
    user_id = uuid4()

    user = SimpleNamespace(id=user_id)
    db = FakeDB(None)

    with pytest.raises(HTTPException) as exc_info:
        get_organization_membership(
            organization_id=organization_id,
            db=db,
            current_user=user,
        )

    assert exc_info.value.status_code == 404
    assert exc_info.value.detail == "Organization not found"


def test_membership_query_checks_both_user_and_organization():
    organization_id = uuid4()
    user_id = uuid4()

    user = SimpleNamespace(id=user_id)
    db = FakeDB(None)

    with pytest.raises(HTTPException):
        get_organization_membership(
            organization_id=organization_id,
            db=db,
            current_user=user,
        )

    assert db.statement is not None

    query_params = db.statement.compile().params.values()

    assert organization_id in query_params
    assert user_id in query_params
