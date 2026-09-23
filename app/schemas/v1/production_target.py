from datetime import datetime
from decimal import Decimal

from app.schemas.base import CamelModel
from pydantic import ConfigDict, Field


class MonthlyTargetCreateRequest(CamelModel):
    article_public_id: str = Field(..., alias="articlePublicId")
    year: int = Field(..., ge=2020, le=2100)
    month: int = Field(..., ge=1, le=12)
    target_quantity: Decimal = Field(..., gt=Decimal(0), alias="targetQuantity")
    is_strict: bool = Field(default=True, alias="isStrict")
    notes: str | None = Field(default=None, max_length=500)


class MonthlyTargetUpdateRequest(CamelModel):
    target_quantity: Decimal | None = Field(default=None, gt=Decimal(0), alias="targetQuantity")
    is_strict: bool | None = Field(default=None, alias="isStrict")
    notes: str | None = Field(default=None, max_length=500)


class MonthlyTargetResponse(CamelModel):
    target_public_id: str = Field(..., alias="targetPublicId")
    article_public_id: str = Field(..., alias="articlePublicId")
    article_number: str = Field(..., alias="articleNumber")
    article_name: str | None = Field(default=None, alias="articleName")
    year: int
    month: int
    target_quantity: Decimal = Field(..., alias="targetQuantity")
    is_strict: bool = Field(..., alias="isStrict")
    notes: str | None = None
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class MonthlyTargetListResponse(CamelModel):
    total: int
    page: int
    limit: int
    items: list[MonthlyTargetResponse]
