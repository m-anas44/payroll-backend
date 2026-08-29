from datetime import datetime
from typing import Optional, List
from beanie import PydanticObjectId
from pydantic import BaseModel, Field, ConfigDict

from app.schemas.index import ProductionStatus


class ProductionQueryParams(BaseModel):
    start_date: Optional[datetime] = Field(default=None, alias="startDate")
    end_date: Optional[datetime] = Field(default=None, alias="endDate")
    worker_id: Optional[str] = Field(default=None, alias="workerId")
    department_id: Optional[str] = Field(default=None, alias="departmentId")
    article_id: Optional[str] = Field(default=None, alias="articleId")
    operation_id: Optional[str] = Field(default=None, alias="operationId")
    status: Optional[ProductionStatus] = None
    entered_by: Optional[str] = Field(default=None, alias="enteredBy")
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=20, ge=1, le=100)

    model_config = ConfigDict(populate_by_name=True)


class ProductionCreateRequest(BaseModel):
    worker_id: PydanticObjectId = Field(..., alias="workerId")
    department_id: PydanticObjectId = Field(..., alias="departmentId")
    article_id: PydanticObjectId = Field(..., alias="articleId")
    operation_id: PydanticObjectId = Field(..., alias="operationId")
    production_date: datetime = Field(..., alias="productionDate")
    quantity: float = Field(..., gt=0)
    notes: Optional[str] = Field(default=None, max_length=500)

    model_config = ConfigDict(populate_by_name=True)


class ProductionItemCreate(BaseModel):
    worker_id: PydanticObjectId = Field(..., alias="workerId")
    department_id: PydanticObjectId = Field(..., alias="departmentId")
    article_id: PydanticObjectId = Field(..., alias="articleId")
    operation_id: PydanticObjectId = Field(..., alias="operationId")
    quantity: float = Field(..., gt=0)
    notes: Optional[str] = Field(default=None, max_length=500)

    model_config = ConfigDict(populate_by_name=True)


class ProductionBatchCreateRequest(BaseModel):
    production_date: datetime = Field(..., alias="productionDate")
    items: List[ProductionItemCreate] = Field(..., min_length=1)

    model_config = ConfigDict(populate_by_name=True)


class ProductionUpdateRequest(BaseModel):
    quantity: Optional[float] = Field(default=None, gt=0)
    production_date: Optional[datetime] = Field(default=None, alias="productionDate")
    notes: Optional[str] = Field(default=None, max_length=500)
    status: Optional[ProductionStatus] = Field(default=None)

    model_config = ConfigDict(populate_by_name=True)


class ProductionStatusUpdateRequest(BaseModel):
    status: ProductionStatus = Field(...)
    entry_ids: List[PydanticObjectId] = Field(..., alias="entryIds", min_length=1)

    model_config = ConfigDict(populate_by_name=True)


class ProductionResponse(BaseModel):
    id: str = Field(..., alias="_id")
    worker_id: str = Field(..., alias="workerId")
    worker_name: Optional[str] = Field(default=None, alias="workerName")
    department_id: str = Field(..., alias="departmentId")
    department_name: Optional[str] = Field(default=None, alias="departmentName")
    article_id: str = Field(..., alias="articleId")
    article_number: Optional[str] = Field(default=None, alias="articleNumber")
    operation_id: str = Field(..., alias="operationId")
    operation_name: Optional[str] = Field(default=None, alias="operationName")
    production_date: datetime = Field(..., alias="productionDate")
    quantity: float
    rate_id: str = Field(..., alias="rateId")
    applied_rate: float = Field(..., alias="appliedRate")
    total_amount: float = Field(..., alias="totalAmount")
    status: ProductionStatus
    entered_by: str = Field(..., alias="enteredBy")
    notes: Optional[str] = None
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    )


class ProductionListResponse(BaseModel):
    total: int
    page: int
    limit: int
    items: List[ProductionResponse]


class ProductionBatchResponse(BaseModel):
    total_submitted: int = Field(..., alias="totalSubmitted")
    total_successful: int = Field(..., alias="totalSuccessful")
    total_failed: int = Field(..., alias="totalFailed")
    created_entries: List[ProductionResponse] = Field(..., alias="createdEntries")
    errors: List[dict] = Field(default_factory=list)

    model_config = ConfigDict(populate_by_name=True)