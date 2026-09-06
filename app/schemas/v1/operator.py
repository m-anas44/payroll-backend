from datetime import datetime

from beanie import PydanticObjectId
from pydantic import ConfigDict, EmailStr, Field

from app.schemas.base import CamelModel
from app.schemas.index import Status, UserRole


class OperatorCreateRequest(CamelModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr = Field(...)
    password: str = Field(..., min_length=8, max_length=128)
    department_ids: list[PydanticObjectId] = Field(default_factory=list, alias="departmentIds")
    status: Status | None = Field(default=Status.ACTIVE)


class OperatorUpdateRequest(CamelModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    email: EmailStr | None = Field(default=None)
    password: str | None = Field(default=None, min_length=8, max_length=128)
    department_ids: list[PydanticObjectId] | None = Field(default=None, alias="departmentIds")
    status: Status | None = Field(default=None)


class OperatorResponse(CamelModel):
    id: str = Field(..., alias="_id")
    name: str
    email: EmailStr
    role: UserRole
    status: Status
    department_ids: list[str] = Field(default_factory=list, alias="departmentIds")
    department_names: list[str] = Field(default_factory=list, alias="departmentNames")
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    )


class OperatorListResponse(CamelModel):
    total: int
    page: int
    limit: int
    items: list[OperatorResponse]
