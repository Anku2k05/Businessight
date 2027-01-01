
from uuid import uuid4
from pathlib import Path

import pytest
from fastapi import HTTPException

from app.services.dataset import get_dataset_by_id


class FakeDB:
    def __init__(self, result=None):
        self.result = result
        self.statement = None

    def scalar(self, statement):
        self.statement = statement
        return self.result


def test_dataset_belongs_to_requested_organization():
    dataset_id = uuid4()
    organization_id = uuid4()

    dataset = type("Dataset", (), {
        "id": dataset_id,
        "organization_id": organization_id,
    })()

    db = FakeDB(dataset)

    result = get_dataset_by_id(
        db=db,
        dataset_id=dataset_id,
        organization_id=organization_id,
    )

    assert result == dataset
    assert result.organization_id == organization_id


def test_dataset_from_another_organization_is_not_accessible():
    db = FakeDB(None)

    with pytest.raises(HTTPException) as exc_info:
        get_dataset_by_id(
            db=db,
            dataset_id=uuid4(),
            organization_id=uuid4(),
        )

    assert exc_info.value.status_code == 404


def test_dataset_query_filters_by_organization():
    dataset_id = uuid4()
    organization_id = uuid4()

    db = FakeDB(None)

    with pytest.raises(HTTPException):
        get_dataset_by_id(
            db=db,
            dataset_id=dataset_id,
            organization_id=organization_id,
        )

    params = db.statement.compile().params.values()

    assert dataset_id in params
    assert organization_id in params
