
import pytest
from pydantic import ValidationError

from app.schemas.auth import UserRegister, UserLogin


def test_valid_user_registration():
    user = UserRegister(
        full_name="Test User",
        email="test@example.com",
        password="StrongPass123",
    )

    assert user.full_name == "Test User"
    assert user.email == "test@example.com"


@pytest.mark.parametrize(
    "payload",
    [
        {
            "full_name": "A",
            "email": "test@example.com",
            "password": "StrongPass123",
        },
        {
            "full_name": "Test User",
            "email": "invalid-email",
            "password": "StrongPass123",
        },
        {
            "full_name": "Test User",
            "email": "test@example.com",
            "password": "123",
        },
        {
            "full_name": "Test User",
            "email": "test@example.com",
            "password": "A" * 129,
        },
    ],
)
def test_invalid_registration_is_rejected(payload):
    with pytest.raises(ValidationError):
        UserRegister(**payload)


def test_valid_login():
    user = UserLogin(
        email="test@example.com",
        password="StrongPass123",
    )

    assert user.email == "test@example.com"


def test_invalid_login_email_is_rejected():
    with pytest.raises(ValidationError):
        UserLogin(
            email="invalid-email",
            password="StrongPass123",
        )
