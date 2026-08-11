from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field, ConfigDict

from app.schemas.index import Status


class DepartmentCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    code: Optional[str] = Field(default=None, max_length=30)
    description: Optional[str] = Field(default=None, max_length=500)
    status: Optional[Status] = Field(default=Status.ACTIVE)

    model_config = ConfigDict(populate_by_name=True)


class DepartmentUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    code: Optional[str] = Field(default=None, max_length=30)
    description: Optional[str] = Field(default=None, max_length=500)
    status: Optional[Status] = Field(default=None)

    model_config = ConfigDict(populate_by_name=True)


class DepartmentResponse(BaseModel):
    id: str = Field(..., alias="_id")
    name: str
    code: Optional[str] = None
    description: Optional[str] = None
    status: Status
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    )


class DepartmentListResponse(BaseModel):
    total: int
    page: int
    limit: int
    items: List[DepartmentResponse]