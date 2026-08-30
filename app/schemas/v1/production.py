from datetime import datetime
from typing import Optional, List
from beanie import PydanticObjectId
from pydantic import BaseModel, Field, ConfigDict, model_validator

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


class ProductionWorkerInput(BaseModel):
    worker_id: PydanticObjectId = Field(..., alias="workerId")
    quantity: Optional[float] = Field(default=None, gt=0)
    effective_rate: Optional[float] = Field(default=None, alias="effectiveRate", gt=0)
    earned_amount: Optional[float] = Field(default=None, alias="earnedAmount", ge=0)

    model_config = ConfigDict(populate_by_name=True)


class ProductionCreateRequest(BaseModel):
    worker_id: Optional[PydanticObjectId] = Field(default=None, alias="workerId")
    workers: Optional[List[ProductionWorkerInput]] = Field(default=None)
    department_id: PydanticObjectId = Field(..., alias="departmentId")
    article_id: PydanticObjectId = Field(..., alias="articleId")
    operation_id: PydanticObjectId = Field(..., alias="operationId")
    production_date: datetime = Field(..., alias="productionDate")
    quantity: Optional[float] = Field(default=None, gt=0)
    is_group_task: Optional[bool] = Field(default=False, alias="isGroupTask")
    total_group_quantity: Optional[float] = Field(default=None, alias="totalGroupQuantity")
    split_mode: Optional[str] = Field(default=None, alias="splitMode")  # "equal" | "custom"
    notes: Optional[str] = Field(default=None, max_length=500)

    model_config = ConfigDict(populate_by_name=True)

    @model_validator(mode="after")
    def validate_worker_assignment(self):
        if not self.worker_id and not self.workers:
            raise ValueError("Either workerId or a non-empty workers array must be provided.")
        if self.workers is not None and len(self.workers) == 0:
            raise ValueError("workers array cannot be empty.")
        if self.is_group_task and (self.total_group_quantity is None or self.total_group_quantity <= 0):
            raise ValueError("totalGroupQuantity must be greater than 0 for group tasks.")
        return self


class ProductionItemCreate(BaseModel):
    worker_id: Optional[PydanticObjectId] = Field(default=None, alias="workerId")
    workers: Optional[List[ProductionWorkerInput]] = Field(default=None)
    department_id: PydanticObjectId = Field(..., alias="departmentId")
    article_id: PydanticObjectId = Field(..., alias="articleId")
    operation_id: PydanticObjectId = Field(..., alias="operationId")
    quantity: Optional[float] = Field(default=None, gt=0)
    is_group_task: Optional[bool] = Field(default=False, alias="isGroupTask")
    total_group_quantity: Optional[float] = Field(default=None, alias="totalGroupQuantity")
    split_mode: Optional[str] = Field(default=None, alias="splitMode")  # "equal" | "custom"
    notes: Optional[str] = Field(default=None, max_length=500)

    model_config = ConfigDict(populate_by_name=True)

    @model_validator(mode="after")
    def validate_worker_assignment(self):
        if not self.worker_id and not self.workers:
            raise ValueError("Either workerId or a non-empty workers array must be provided.")
        if self.workers is not None and len(self.workers) == 0:
            raise ValueError("workers array cannot be empty.")
        if self.is_group_task and (self.total_group_quantity is None or self.total_group_quantity <= 0):
            raise ValueError("totalGroupQuantity must be greater than 0 for group tasks.")
        return self


class ProductionBatchCreateRequest(BaseModel):
    production_date: datetime = Field(..., alias="productionDate")
    items: List[ProductionItemCreate] = Field(..., min_length=1)

    model_config = ConfigDict(populate_by_name=True)


class ProductionUpdateRequest(BaseModel):
    article_id: Optional[PydanticObjectId] = Field(default=None, alias="articleId")
    operation_id: Optional[PydanticObjectId] = Field(default=None, alias="operationId")
    quantity: Optional[float] = Field(default=None, gt=0)
    production_date: Optional[datetime] = Field(default=None, alias="productionDate")
    notes: Optional[str] = Field(default=None, max_length=500)
    status: Optional[ProductionStatus] = Field(default=None)
    workers: Optional[List[ProductionWorkerInput]] = Field(default=None)
    is_group_task: Optional[bool] = Field(default=None, alias="isGroupTask")
    total_group_quantity: Optional[float] = Field(default=None, alias="totalGroupQuantity")
    split_mode: Optional[str] = Field(default=None, alias="splitMode")

    model_config = ConfigDict(populate_by_name=True)



class ProductionStatusUpdateRequest(BaseModel):
    status: ProductionStatus = Field(...)
    entry_ids: List[PydanticObjectId] = Field(..., alias="entryIds", min_length=1)

    model_config = ConfigDict(populate_by_name=True)


class ProductionWorkerResponse(BaseModel):
    worker_id: str = Field(..., alias="workerId")
    worker_name: Optional[str] = Field(default=None, alias="workerName")
    quantity: float
    effective_rate: float = Field(..., alias="effectiveRate")
    earned_amount: float = Field(..., alias="earnedAmount")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    )


class ProductionResponse(BaseModel):
    id: str = Field(..., alias="_id")
    worker_id: Optional[str] = Field(default=None, alias="workerId")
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
    applied_rate: Optional[float] = Field(default=None, alias="appliedRate")
    total_amount: float = Field(..., alias="totalAmount")
    workers: List[ProductionWorkerResponse] = Field(default_factory=list)
    is_group_task: bool = Field(default=False, alias="isGroupTask")
    total_group_quantity: Optional[float] = Field(default=None, alias="totalGroupQuantity")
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