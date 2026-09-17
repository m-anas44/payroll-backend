from datetime import datetime

from beanie import PydanticObjectId
from pydantic import ConfigDict, Field

from app.schemas.base import CamelModel
from app.schemas.index import Status


class OperationCreateRequest(CamelModel):
    name: str = Field(..., min_length=2, max_length=150)
    department_id: PydanticObjectId = Field(..., alias="departmentId")
    status: Status | None = Field(default=Status.ACTIVE)


class OperationUpdateRequest(CamelModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    code: str | None = Field(default=None, max_length=50)
    department_id: PydanticObjectId | None = Field(default=None, alias="departmentId")
    status: Status | None = Field(default=None)


class OperationResponse(CamelModel):
    id: str = Field(..., alias="_id")
    name: str
    code: str | None = None
    department_id: str = Field(..., alias="departmentId")
    department_name: str = Field(..., alias="departmentName")
    status: Status
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    )


class OperationListResponse(CamelModel):
    total: int
    page: int
    limit: int
    items: list[OperationResponse]