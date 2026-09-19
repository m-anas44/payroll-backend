from datetime import datetime

from beanie import PydanticObjectId
from pydantic import ConfigDict, Field

from app.schemas.base import CamelModel
from app.schemas.index import Status


class OperationCreateRequest(CamelModel):
    name: str = Field(..., min_length=2, max_length=150)
    code: str | None = Field(default=None, max_length=50)
    article_public_id: str = Field(..., alias="articlePublicId")
    department_id: PydanticObjectId = Field(..., alias="departmentId")
    required_workers: int = Field(default=1, ge=1, alias="requiredWorkers")
    status: Status | None = Status.ACTIVE


class OperationUpdateRequest(CamelModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    code: str | None = Field(default=None, max_length=50)
    department_id: PydanticObjectId | None = Field(default=None, alias="departmentId")
    required_workers: int | None = Field(default=None, ge=1, alias="requiredWorkers")
    status: Status | None = None


class OperationResponse(CamelModel):
    operation_public_id: str
    name: str
    code: str | None = None
    article_public_id: str
    article_number: str
    department_id: str
    department_name: str
    required_workers: int
    status: Status
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class OperationListResponse(CamelModel):
    total: int
    page: int
    limit: int
    items: list[OperationResponse]