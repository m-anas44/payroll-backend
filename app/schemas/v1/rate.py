from datetime import datetime
from decimal import Decimal

from pydantic import ConfigDict, Field

from app.schemas.base import CamelModel
from app.schemas.index import RateStatus


class RateCreateRequest(CamelModel):
    operation_id: str = Field(..., alias="operationId")
    amount: Decimal = Field(..., gt=Decimal("0"))
    effective_from: datetime | None = Field(default=None, alias="effectiveFrom")
    effective_to: datetime | None = Field(default=None, alias="effectiveTo")
    status: RateStatus | None = Field(default=RateStatus.ACTIVE)


class RateUpdateRequest(CamelModel):
    amount: Decimal | None = Field(default=None, gt=Decimal("0"))
    effective_from: datetime | None = Field(default=None, alias="effectiveFrom")
    effective_to: datetime | None = Field(default=None, alias="effectiveTo")
    status: RateStatus | None = Field(default=None)


class RateResponse(CamelModel):
    id: str = Field(..., alias="_id")
    operation_id: str = Field(..., alias="operationId")
    amount: Decimal
    effective_from: datetime = Field(..., alias="effectiveFrom")
    effective_to: datetime | None = Field(default=None, alias="effectiveTo")
    status: RateStatus
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    )


class RateListResponse(CamelModel):
    total: int
    page: int
    limit: int
    items: list[RateResponse]