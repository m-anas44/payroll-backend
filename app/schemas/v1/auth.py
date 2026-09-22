from datetime import datetime

from app.schemas.base import CamelModel
from app.schemas.index import Status, UserRole
from pydantic import ConfigDict, EmailStr, Field


class RegisterRequest(CamelModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr = Field(...)
    password: str = Field(..., min_length=8, max_length=128)
    role: UserRole | None = Field(default=UserRole.OPERATOR)


class RegisterResponse(CamelModel):
    user_public_id: str = Field(..., alias="userPublicId")
    name: str
    email: EmailStr
    role: UserRole
    status: Status
    created_at: datetime = Field(..., alias="createdAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    )


class LoginRequest(CamelModel):
    email: EmailStr
    role: UserRole
    password: str = Field(..., min_length=1, max_length=128)


class UserSummary(CamelModel):
    user_public_id: str = Field(default="", alias="userPublicId")
    id: str | None = Field(default=None)  # Kept for backward compatibility
    name: str
    email: EmailStr
    role: UserRole
    status: Status

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    )


class LoginResponse(CamelModel):
    access_token: str = Field(..., alias="accessToken")
    refresh_token: str = Field(..., alias="refreshToken")
    user: UserSummary


class RefreshRequest(CamelModel):
    refresh_token: str = Field(..., alias="refreshToken")


class RefreshResponse(CamelModel):
    access_token: str = Field(..., alias="accessToken")
    refresh_token: str = Field(..., alias="refreshToken")