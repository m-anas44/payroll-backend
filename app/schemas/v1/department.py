from datetime import datetime

from pydantic import ConfigDict, Field

from app.schemas.base import CamelModel
from app.schemas.index import Status


class DepartmentCreateRequest(CamelModel):
    name: str = Field(..., min_length=2, max_length=100)
    code: str | None = Field(default=None, max_length=30)
    description: str | None = Field(default=None, max_length=500)
    status: Status | None = Field(default=Status.ACTIVE)


class DepartmentUpdateRequest(CamelModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    code: str | None = Field(default=None, max_length=30)
    description: str | None = Field(default=None, max_length=500)
    status: Status | None = Field(default=None)


class DepartmentResponse(CamelModel):
    id: str = Field(..., alias="_id")
    name: str
    code: str | None = None
    description: str | None = None
    status: Status
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    )


class DepartmentListResponse(CamelModel):
    total: int
    page: int
    limit: int
    items: list[DepartmentResponse]