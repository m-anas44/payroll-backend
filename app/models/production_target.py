from decimal import Decimal
from typing import ClassVar

from beanie import PydanticObjectId
from pydantic import ConfigDict, Field
from pymongo import IndexModel

from app.models.base import Base


class ArticleMonthlyTarget(Base):
    article_id: PydanticObjectId = Field(..., alias="articleId")
    year: int = Field(..., ge=2020, le=2100)
    month: int = Field(..., ge=1, le=12)
    target_quantity: Decimal = Field(..., gt=Decimal(0), alias="targetQuantity")
    is_strict: bool = Field(default=True, alias="isStrict")
    notes: str | None = Field(default=None, max_length=500)
    created_by: PydanticObjectId = Field(..., alias="createdBy")

    class Settings:
        name = "article_monthly_targets"
        keep_nulls = False
        indexes: ClassVar[list[IndexModel]] = [
            IndexModel(
                [("articleId", 1), ("year", 1), ("month", 1)],
                unique=True,
            ),
        ]

    model_config = ConfigDict(
        validate_by_name=True,
        validate_by_alias=True,
        arbitrary_types_allowed=True,
    )
