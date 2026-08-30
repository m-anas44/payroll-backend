from datetime import datetime
from typing import Optional, List

from beanie import PydanticObjectId
from pydantic import BaseModel, ConfigDict, Field
from pymongo import IndexModel

from app.models.base import Base
from app.schemas.index import ProductionStatus


class ProductionWorkerEntry(BaseModel):
    worker_id: PydanticObjectId = Field(
        ...,
        alias="workerId",
    )
    quantity: float = Field(
        ...,
        gt=0,
    )
    effective_rate: float = Field(
        ...,
        alias="effectiveRate",
        gt=0,
    )
    earned_amount: float = Field(
        ...,
        alias="earnedAmount",
        ge=0,
    )

    model_config = ConfigDict(
        populate_by_name=True,
        serialize_by_alias=True,
        arbitrary_types_allowed=True,
    )


class ProductionEntry(Base):

    worker_id: Optional[PydanticObjectId] = Field(
        default=None,
        alias="workerId",
    )

    department_id: PydanticObjectId = Field(
        ...,
        alias="departmentId",
    )

    article_id: PydanticObjectId = Field(
        ...,
        alias="articleId",
    )

    operation_id: PydanticObjectId = Field(
        ...,
        alias="operationId",
    )

    production_date: datetime = Field(
        ...,
        alias="productionDate",
    )

    quantity: Optional[float] = Field(
        default=None,
        gt=0,
    )

    rate_id: PydanticObjectId = Field(
        ...,
        alias="rateId",
    )

    applied_rate: Optional[float] = Field(
        default=None,
        alias="appliedRate",
        gt=0,
    )

    total_amount: float = Field(
        ...,
        alias="totalAmount",
        ge=0,
    )

    workers: Optional[List[ProductionWorkerEntry]] = Field(
        default=None,
        alias="workers",
    )

    is_group_task: Optional[bool] = Field(
        default=False,
        alias="isGroupTask",
    )

    total_group_quantity: Optional[float] = Field(
        default=None,
        alias="totalGroupQuantity",
    )

    status: ProductionStatus = Field(
        default=ProductionStatus.SUBMITTED,
    )

    entered_by: PydanticObjectId = Field(
        ...,
        alias="enteredBy",
    )

    notes: Optional[str] = Field(
        default=None,
        max_length=500,
    )

    class Settings:
        name = "production_entries"
        keep_nulls = False

        indexes = [
            IndexModel(
                [
                    ("workerId", 1),
                    ("productionDate", 1),
                ],
            ),
            IndexModel(
                [
                    ("workers.workerId", 1),
                    ("productionDate", 1),
                ],
            ),
            IndexModel(
                [
                    ("departmentId", 1),
                    ("productionDate", 1),
                ],
            ),
            IndexModel(
                [
                    ("articleId", 1),
                    ("operationId", 1),
                ],
            ),
            IndexModel(
                [("enteredBy", 1)],
            ),
            IndexModel(
                [("productionDate", 1)],
            ),
            IndexModel(
                [("status", 1)],
            ),
            IndexModel(
                [
                    ("workerId", 1),
                    ("productionDate", 1),
                    ("articleId", 1),
                ],
            ),
        ]

    model_config = ConfigDict(
        validate_by_name=True,
        validate_by_alias=True,
        arbitrary_types_allowed=True,
    )

