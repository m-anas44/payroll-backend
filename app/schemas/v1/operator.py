from datetime import datetime

from pydantic import ConfigDict, EmailStr, Field

from app.schemas.base import CamelModel
from app.schemas.index import Status, UserRole


class OperatorCreateRequest(CamelModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr = Field(...)
    department_public_ids: list[str] = Field(
        default_factory=list,
        alias="departmentPublicIds",
        description="List of department public IDs assigned to this operator",
    )
    status: Status | None = Field(default=Status.ACTIVE)


class OperatorUpdateRequest(CamelModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    email: EmailStr | None = Field(default=None)
    department_public_ids: list[str] | None = Field(
        default=None,
        alias="departmentPublicIds",
    )
    status: Status | None = Field(default=None)


class OperatorResponse(CamelModel):
    user_public_id: str = Field(..., alias="userPublicId")
    name: str
    email: EmailStr
    role: UserRole
    status: Status
    department_public_ids: list[str] = Field(
        default_factory=list,
        alias="departmentPublicIds",
    )
    department_names: list[str] = Field(
        default_factory=list,
        alias="departmentNames",
    )
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    )


class OperatorCreateResponse(OperatorResponse):
    generated_password: str = Field(
        ...,
        alias="generatedPassword",
        description="One-time plain text generated password for admin handover",
    )


class OperatorPasswordRotateResponse(CamelModel):
    user_public_id: str = Field(..., alias="userPublicId")
    name: str
    email: EmailStr
    generated_password: str = Field(
        ...,
        alias="generatedPassword",
        description="New plain text generated password",
    )
    message: str


class OperatorListResponse(CamelModel):
    total: int
    page: int
    limit: int
    items: list[OperatorResponse]