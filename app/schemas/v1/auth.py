from typing import List, Optional
from beanie import PydanticObjectId
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from datetime import datetime

from app.schemas.index import UserRole, Status


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr = Field(...)
    password: str = Field(..., min_length=8, max_length=128)
    role: Optional[UserRole] = Field(default=UserRole.OPERATOR)

    model_config = ConfigDict(
        populate_by_name=True,
    )


class RegisterResponse(BaseModel):
    id: str = Field(..., alias="_id")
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


class LoginRequest(BaseModel):
    email: EmailStr
    role: UserRole
    password: str


class UserSummary(BaseModel):
    id: str
    name: str
    email: EmailStr
    role: UserRole
    status: Status


class LoginResponse(BaseModel):
    access_token: str = Field(..., alias="accessToken")
    refresh_token: str = Field(..., alias="refreshToken")
    user: UserSummary

    model_config = ConfigDict(
        populate_by_name=True,
    )


class RefreshRequest(BaseModel):
    refresh_token: str = Field(..., alias="refreshToken")

    model_config = ConfigDict(populate_by_name=True)


class RefreshResponse(BaseModel):
    access_token: str = Field(..., alias="accessToken")

    model_config = ConfigDict(populate_by_name=True)