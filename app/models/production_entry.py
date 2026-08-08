from datetime import date
from decimal import Decimal
from typing import Optional

from beanie import PydanticObjectId
from pydantic import ConfigDict, Field
from pymongo import IndexModel

from app.models.base import Base
from app.schemas.index import ProductionStatus


class ProductionEntry(Base):

    worker_id: PydanticObjectId = Field(
        ...,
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

    production_date: date = Field(
        ...,
        alias="productionDate",
    )

    quantity: Decimal = Field(
        ...,
        gt=0,
    )

    rate_id: PydanticObjectId = Field(
        ...,
        alias="rateId",
    )

    applied_rate: Decimal = Field(
        ...,
        alias="appliedRate",
        gt=0,
    )

    total_amount: Decimal = Field(
        ...,
        alias="totalAmount",
        ge=0,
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
