from datetime import datetime
from decimal import Decimal

from beanie import PydanticObjectId
from pydantic import ConfigDict, Field
from pymongo import IndexModel

from app.models.base import Base
from app.schemas.index import RateStatus


class Rate(Base):
    operation_id: PydanticObjectId = Field(
        ...,
        alias="operationId",
    )

    amount: Decimal = Field(
        ...,
        gt=Decimal("0"),
    )

    effective_from: datetime = Field(
        ...,
        alias="effectiveFrom",
    )

    effective_to: datetime | None = Field(
        default=None,
        alias="effectiveTo",
    )

    status: RateStatus = Field(
        default=RateStatus.ACTIVE,
    )

    class Settings:
        name = "rates"
        keep_nulls = True

        indexes = [
            IndexModel(
                [
                    ("departmentId", 1),
                    ("articleId", 1),
                    ("operationId", 1),
                    ("effectiveFrom", 1),
                    ("effectiveTo", 1),
                ],
            ),
            IndexModel(
                [("departmentId", 1)],
            ),
            IndexModel(
                [("articleId", 1)],
            ),
            IndexModel(
                [("operationId", 1)],
            ),
            IndexModel(
                [("effectiveFrom", 1)],
            ),
            IndexModel(
                [("effectiveTo", 1)],
            ),
        ]

    model_config = ConfigDict(
        validate_by_name=True,
        validate_by_alias=True,
        arbitrary_types_allowed=True,
    )