
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from uuid import UUID

class UserRegister(BaseModel):
    """
    Data required when a new user registers.
    """

    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    
class UserResponse(BaseModel):
    """
    Safe user information returned by the API.
    Never expose password_hash.
    """

    id: UUID
    full_name: str
    email: EmailStr
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
