from typing import Optional

from beanie import PydanticObjectId
from pydantic import ConfigDict, Field
from pymongo import IndexModel

from app.models.base import Base
from app.schemas.index import Status


class Operation(Base):
    name: str = Field(
        ...,
        min_length=2,
        max_length=150,
    )

    code: Optional[str] = Field(
        default=None,
        max_length=50,
    )

    article_id: PydanticObjectId = Field(
        ...,
        alias="articleId",
    )

    department_id: PydanticObjectId = Field(
        ...,
        alias="departmentId",
    )

    status: Status = Field(
        default=Status.ACTIVE,
    )

    class Settings:
        name = "operations"
        keep_nulls = False

        indexes = [
            # Code Uniqueness (sparse allows nulls before code generation)
            IndexModel(
                [("code", 1)],
                unique=True,
                sparse=True,
            ),
            # Single Field Query Indexes
            IndexModel([("article_id", 1)]),
            IndexModel([("department_id", 1)]),
            # Compound Index for Article + Department filters
            IndexModel([("article_id", 1), ("department_id", 1)]),
            # Prevent duplicate operation names within the SAME article
            IndexModel(
                [("article_id", 1), ("name", 1)],
                unique=True,
            ),
        ]

    model_config = ConfigDict(
        validate_by_name=True,
        validate_by_alias=True,
        arbitrary_types_allowed=True,
    )