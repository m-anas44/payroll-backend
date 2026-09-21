from datetime import datetime
from decimal import Decimal
from typing import Any

from app.core.utils import BsonDecimal
from app.schemas.base import CamelModel
from app.schemas.index import ProductionStatus
from beanie import PydanticObjectId
from pydantic import BaseModel, ConfigDict, Field, model_validator


class ProductionWorkerEntry(BaseModel):
    """Internal representation stored inside MongoDB ProductionEntry document."""
    worker_id: PydanticObjectId = Field(
        ...,
        alias="workerId",
    )
    quantity: BsonDecimal = Field(
        ...,
        gt=Decimal(0),
    )
    effective_rate: BsonDecimal = Field(
        ...,
        alias="effectiveRate",
        gt=Decimal(0),
    )
    earned_amount: BsonDecimal = Field(
        ...,
        alias="earnedAmount",
        ge=Decimal(0),
    )

    model_config = ConfigDict(
        populate_by_name=True,
        serialize_by_alias=True,
        arbitrary_types_allowed=True,
    )


class ProductionWorkerInput(CamelModel):
    worker_public_id: str = Field(..., alias="workerPublicId")
    quantity: Decimal | None = Field(default=None, gt=Decimal(0))
    effective_rate: Decimal | None = Field(default=None, alias="effectiveRate", gt=Decimal(0))
    earned_amount: Decimal | None = Field(default=None, alias="earnedAmount", ge=Decimal(0))


class ProductionQueryParams(CamelModel):
    start_date: datetime | None = Field(default=None, alias="startDate")
    end_date: datetime | None = Field(default=None, alias="endDate")
    worker_public_id: str | None = Field(default=None, alias="workerPublicId")
    department_public_id: str | None = Field(default=None, alias="departmentPublicId")
    article_public_id: str | None = Field(default=None, alias="articlePublicId")
    operation_public_id: str | None = Field(default=None, alias="operationPublicId")
    status: ProductionStatus | None = None
    entered_by: str | None = Field(default=None, alias="enteredBy")
    page: int = Field(default=1, ge=1)
    limit: int = Field(default=20, ge=1, le=100)


class ProductionCreateRequest(CamelModel):
    worker_public_id: str | None = Field(default=None, alias="workerPublicId")
    workers: list[ProductionWorkerInput] | None = Field(default=None)
    department_public_id: str = Field(..., alias="departmentPublicId")
    article_public_id: str = Field(..., alias="articlePublicId")
    operation_public_id: str = Field(..., alias="operationPublicId")
    production_date: datetime = Field(..., alias="productionDate")
    quantity: Decimal | None = Field(default=None, gt=Decimal(0))
    is_group_task: bool | None = Field(default=False, alias="isGroupTask")
    total_group_quantity: Decimal | None = Field(default=None, alias="totalGroupQuantity")
    split_mode: str | None = Field(default=None, alias="splitMode")  # "equal" | "custom"
    notes: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validate_worker_assignment(self) -> "ProductionCreateRequest":
        if not self.worker_public_id and not self.workers:
            raise ValueError("Either workerPublicId or a non-empty workers array must be provided.")
        if self.workers is not None and len(self.workers) == 0:
            raise ValueError("workers array cannot be empty.")
        if self.is_group_task and (self.total_group_quantity is None or self.total_group_quantity <= Decimal(0)):
            raise ValueError("totalGroupQuantity must be greater than 0 for group tasks.")
        return self


class ProductionItemCreate(CamelModel):
    worker_public_id: str | None = Field(default=None, alias="workerPublicId")
    workers: list[ProductionWorkerInput] | None = Field(default=None)
    department_public_id: str = Field(..., alias="departmentPublicId")
    article_public_id: str = Field(..., alias="articlePublicId")
    operation_public_id: str = Field(..., alias="operationPublicId")
    quantity: Decimal | None = Field(default=None, gt=Decimal(0))
    is_group_task: bool | None = Field(default=False, alias="isGroupTask")
    total_group_quantity: Decimal | None = Field(default=None, alias="totalGroupQuantity")
    split_mode: str | None = Field(default=None, alias="splitMode")  # "equal" | "custom"
    notes: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validate_worker_assignment(self) -> "ProductionItemCreate":
        if not self.worker_public_id and not self.workers:
            raise ValueError("Either workerPublicId or a non-empty workers array must be provided.")
        if self.workers is not None and len(self.workers) == 0:
            raise ValueError("workers array cannot be empty.")
        if self.is_group_task and (self.total_group_quantity is None or self.total_group_quantity <= Decimal(0)):
            raise ValueError("totalGroupQuantity must be greater than 0 for group tasks.")
        return self


class ProductionBatchCreateRequest(CamelModel):
    production_date: datetime = Field(..., alias="productionDate")
    items: list[ProductionItemCreate] = Field(..., min_length=1)


class ProductionUpdateRequest(CamelModel):
    article_public_id: str | None = Field(default=None, alias="articlePublicId")
    operation_public_id: str | None = Field(default=None, alias="operationPublicId")
    department_public_id: str | None = Field(default=None, alias="departmentPublicId")
    worker_public_id: str | None = Field(default=None, alias="workerPublicId")
    workers: list[ProductionWorkerInput] | None = Field(default=None)
    quantity: Decimal | None = Field(default=None, gt=Decimal(0))
    production_date: datetime | None = Field(default=None, alias="productionDate")
    notes: str | None = Field(default=None, max_length=500)
    status: ProductionStatus | None = Field(default=None)
    is_group_task: bool | None = Field(default=None, alias="isGroupTask")
    total_group_quantity: Decimal | None = Field(default=None, alias="totalGroupQuantity")
    split_mode: str | None = Field(default=None, alias="splitMode")


class ProductionStatusUpdateRequest(CamelModel):
    status: ProductionStatus = Field(...)
    entry_ids: list[str] = Field(..., alias="entryIds", min_length=1)


class ProductionWorkerResponse(CamelModel):
    worker_public_id: str = Field(..., alias="workerPublicId")
    worker_name: str | None = Field(default=None, alias="workerName")
    quantity: Decimal
    effective_rate: Decimal = Field(..., alias="effectiveRate")
    earned_amount: Decimal = Field(..., alias="earnedAmount")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class ProductionResponse(CamelModel):
    production_public_id: str = Field(..., alias="productionPublicId")
    worker_public_id: str | None = Field(default=None, alias="workerPublicId")
    worker_name: str | None = Field(default=None, alias="workerName")
    department_public_id: str = Field(..., alias="departmentPublicId")
    department_name: str | None = Field(default=None, alias="departmentName")
    article_public_id: str = Field(..., alias="articlePublicId")
    article_number: str | None = Field(default=None, alias="articleNumber")
    operation_public_id: str = Field(..., alias="operationPublicId")
    operation_name: str | None = Field(default=None, alias="operationName")
    production_date: datetime = Field(..., alias="productionDate")
    quantity: Decimal | None = Field(default=None)
    rate_public_id: str | None = Field(default=None, alias="ratePublicId")
    applied_rate: Decimal | None = Field(default=None, alias="appliedRate")
    total_amount: Decimal = Field(..., alias="totalAmount")
    workers: list[ProductionWorkerResponse] = Field(default_factory=list)
    is_group_task: bool = Field(default=False, alias="isGroupTask")
    total_group_quantity: Decimal | None = Field(default=None, alias="totalGroupQuantity")
    status: ProductionStatus
    entered_by_name: str | None = Field(default=None, alias="enteredByName")
    entered_by_role: str | None = Field(default=None, alias="enteredByRole")
    entered_by_email: str | None = Field(default=None, alias="enteredByEmail")
    notes: str | None = None
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class ProductionListResponse(CamelModel):
    total: int
    page: int
    limit: int
    items: list[ProductionResponse]


class ProductionBatchResponse(CamelModel):
    total_submitted: int = Field(..., alias="totalSubmitted")
    total_successful: int = Field(..., alias="totalSuccessful")
    total_failed: int = Field(..., alias="totalFailed")
    created_entries: list[ProductionResponse] = Field(..., alias="createdEntries")
    errors: list[dict[str, Any]] = Field(default_factory=list)
