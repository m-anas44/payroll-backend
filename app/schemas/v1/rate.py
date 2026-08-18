from datetime import date, datetime
from decimal import Decimal
from typing import Optional, List
from beanie import PydanticObjectId
from pydantic import BaseModel, Field, ConfigDict

from app.schemas.index import RateStatus


class RateCreateRequest(BaseModel):
    department_id: PydanticObjectId = Field(..., alias="departmentId")
    article_id: PydanticObjectId = Field(..., alias="articleId")
    operation_id: PydanticObjectId = Field(..., alias="operationId")
    amount: Decimal = Field(..., gt=0)
    effective_from: date = Field(..., alias="effectiveFrom")
    effective_to: Optional[date] = Field(default=None, alias="effectiveTo")
    status: Optional[RateStatus] = Field(default=RateStatus.ACTIVE)

    model_config = ConfigDict(populate_by_name=True)


class RateUpdateRequest(BaseModel):
    amount: Optional[Decimal] = Field(default=None, gt=0)
    effective_from: Optional[date] = Field(default=None, alias="effectiveFrom")
    effective_to: Optional[date] = Field(default=None, alias="effectiveTo")
    status: Optional[RateStatus] = Field(default=None)

    model_config = ConfigDict(populate_by_name=True)


class RateResponse(BaseModel):
    id: str = Field(..., alias="_id")
    department_id: str = Field(..., alias="departmentId")
    article_id: str = Field(..., alias="articleId")
    operation_id: str = Field(..., alias="operationId")
    amount: Decimal
    effective_from: date = Field(..., alias="effectiveFrom")
    effective_to: Optional[date] = Field(default=None, alias="effectiveTo")
    status: RateStatus
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    )


class RateListResponse(BaseModel):
    total: int
    page: int
    limit: int
    items: List[RateResponse]