from datetime import date
from decimal import Decimal
from typing import Optional

from beanie import PydanticObjectId
from pydantic import ConfigDict, Field
from pymongo import IndexModel

from app.models.base import Base
from app.schemas.index import RateStatus


class Rate(Base):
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

    amount: Decimal = Field(
        ...,
        gt=0,
    )

    effective_from: date = Field(
        ...,
        alias="effectiveFrom",
    )

    effective_to: Optional[date] = Field(
        default=None,
        alias="effectiveTo",
    )

    status: RateStatus = Field(
        default=RateStatus.ACTIVE,
    )

    class Settings:
        name = "rates"
        keep_nulls = False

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