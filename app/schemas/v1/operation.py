from datetime import datetime
from typing import Optional, List
from beanie import PydanticObjectId
from pydantic import BaseModel, Field, ConfigDict

from app.schemas.index import Status


class OperationCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    article_id: PydanticObjectId = Field(..., alias="articleId")
    department_id: PydanticObjectId = Field(..., alias="departmentId")
    status: Optional[Status] = Field(default=Status.ACTIVE)

    model_config = ConfigDict(populate_by_name=True)


class OperationUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    code: Optional[str] = Field(default=None, max_length=50)
    article_id: Optional[PydanticObjectId] = Field(default=None, alias="articleId")
    department_id: Optional[PydanticObjectId] = Field(default=None, alias="departmentId")
    status: Optional[Status] = Field(default=None)

    model_config = ConfigDict(populate_by_name=True)


class OperationResponse(BaseModel):
    id: str = Field(..., alias="_id")
    name: str
    code: Optional[str] = None
    article_id: str = Field(..., alias="articleId")
    article_number: str = Field(..., alias="articleNumber")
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


class OperationListResponse(BaseModel):
    total: int
    page: int
    limit: int
    items: List[OperationResponse]