from datetime import datetime
from decimal import Decimal
from typing import ClassVar

from beanie import PydanticObjectId
from pydantic import ConfigDict, Field
from pymongo import IndexModel

from app.core.utils import generate_public_id
from app.models.base import Base
from app.schemas.index import RateStatus


class Rate(Base):
    rate_public_id: str = Field(
        default_factory=lambda: generate_public_id("rat"),
        alias="ratePublicId",
    )
    operation_id: PydanticObjectId = Field(
        ...,
        alias="operationId",
    )
    amount: Decimal = Field(
        ...,
        gt=Decimal(0),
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
        indexes: ClassVar[list[IndexModel]] = [
            IndexModel([("ratePublicId", 1)], unique=True),
            IndexModel([("operationId", 1), ("status", 1)]),
            IndexModel([("operationId", 1), ("effectiveFrom", -1)]),
            IndexModel([("status", 1)]),
        ]

    model_config = ConfigDict(
        validate_by_name=True,
        validate_by_alias=True,
        arbitrary_types_allowed=True,
    )