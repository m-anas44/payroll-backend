from datetime import datetime
from decimal import Decimal

from pydantic import ConfigDict, Field

from app.schemas.base import CamelModel
from app.schemas.index import RateStatus


class RateCreateRequest(CamelModel):
    article_public_id: str = Field(
        ...,
        alias="articlePublicId",
        description="Article public ID",
    )
    operation_public_id: str = Field(
        ...,
        alias="operationPublicId",
        description="Operation public ID",
    )
    amount: Decimal = Field(..., gt=Decimal(0))
    effective_from: datetime | None = Field(default=None, alias="effectiveFrom")
    effective_to: datetime | None = Field(default=None, alias="effectiveTo")
    status: RateStatus | None = RateStatus.ACTIVE


class RateUpdateRequest(CamelModel):
    amount: Decimal = Field(..., gt=Decimal(0))
    effective_from: datetime | None = Field(default=None, alias="effectiveFrom")
    effective_to: datetime | None = Field(default=None, alias="effectiveTo")


class RateResponse(CamelModel):
    rate_public_id: str
    article_public_id: str
    article_number: str
    operation_public_id: str
    operation_name: str
    operation_code: str | None = None
    amount: Decimal = Decimal("0.00")
    effective_from: datetime
    effective_to: datetime | None = None
    status: RateStatus
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class RateListResponse(CamelModel):
    total: int
    page: int
    limit: int
    items: list[RateResponse]