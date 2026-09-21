from datetime import datetime
from decimal import Decimal
from typing import ClassVar

from app.core.utils import generate_public_id
from app.models.base import Base
from app.schemas.index import ProductionStatus
from app.schemas.v1.production import BsonDecimal, ProductionWorkerEntry
from beanie import PydanticObjectId
from pydantic import ConfigDict, Field
from pymongo import IndexModel


class ProductionEntry(Base):
    production_public_id: str = Field(
        default_factory=lambda: generate_public_id("prod_"),
        alias="productionPublicId",
    )

    worker_id: PydanticObjectId | None = Field(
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

    quantity: BsonDecimal | None = Field(
        default=None,
        gt=Decimal(0),
    )

    rate_id: PydanticObjectId = Field(
        ...,
        alias="rateId",
    )

    applied_rate: BsonDecimal | None = Field(
        default=None,
        alias="appliedRate",
        gt=Decimal(0),
    )

    total_amount: BsonDecimal = Field(
        ...,
        alias="totalAmount",
        ge=Decimal(0),
    )

    workers: list[ProductionWorkerEntry] | None = Field(
        default=None,
        alias="workers",
    )

    is_group_task: bool | None = Field(
        default=False,
        alias="isGroupTask",
    )

    total_group_quantity: BsonDecimal | None = Field(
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

    notes: str | None = Field(
        default=None,
        max_length=500,
    )

    class Settings:
        name = "production_entries"
        keep_nulls = False

        indexes: ClassVar[list[IndexModel]] = [
            IndexModel(
                [("productionPublicId", 1)],
                unique=True,
            ),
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
