from datetime import datetime
from decimal import Decimal

from pydantic import ConfigDict, Field, field_validator

from app.schemas.base import CamelModel
from app.schemas.index import RateStatus, Status


class ArticleOperation(CamelModel):
    operation_id: str = Field(..., alias="operationId")
    required_workers: int = Field(default=1, ge=1, alias="requiredWorkers")


class OperationRateRecord(CamelModel):
    rate_public_id: str
    amount: Decimal
    effective_from: datetime
    effective_to: datetime | None = None
    status: RateStatus


class ArticleOperationResponse(CamelModel):
    operation_id: str
    operation_public_id: str | None = None
    operation_name: str | None = None
    operation_code: str | None = None
    department_id: str | None = None
    department_name: str | None = None
    required_workers: int = 1
    sequence: int | None = None
    current_rate: Decimal = Decimal("0.00")
    rate_history: list[OperationRateRecord] = Field(default_factory=list)

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class ArticleCreateRequest(CamelModel):
    article_number: str = Field(..., alias="articleNumber", min_length=1, max_length=100)
    name: str | None = Field(default=None, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    status: Status | None = Status.ACTIVE
    operations: list[ArticleOperation] = Field(default_factory=list)

    @field_validator("operations")
    @classmethod
    def validate_unique_operations(cls, ops: list[ArticleOperation]) -> list[ArticleOperation]:
        seen = set()
        for op in ops:
            if op.operation_id in seen:
                raise ValueError(f"Duplicate operationId '{op.operation_id}' found in article definition.")
            seen.add(op.operation_id)
        return ops


class ArticleUpdateRequest(CamelModel):
    article_number: str | None = Field(default=None, alias="articleNumber", min_length=1, max_length=100)
    name: str | None = Field(default=None, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    status: Status | None = None
    operations: list[ArticleOperation] | None = None

    @field_validator("operations")
    @classmethod
    def validate_unique_operations(cls, ops: list[ArticleOperation] | None) -> list[ArticleOperation] | None:
        if ops is None:
            return ops
        seen = set()
        for op in ops:
            if op.operation_id in seen:
                raise ValueError(f"Duplicate operationId '{op.operation_id}' found in update payload.")
            seen.add(op.operation_id)
        return ops


class ArticleResponse(CamelModel):
    id: str
    article_public_id: str
    article_number: str
    name: str | None = None
    description: str | None = None
    status: Status
    total_operations: int = 0
    total_crew_required: int = 0
    total_piece_rate: Decimal = Decimal("0.00")
    operations: list[ArticleOperationResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class ArticleListResponse(CamelModel):
    total: int
    page: int
    limit: int
    items: list[ArticleResponse]