from typing import ClassVar

from beanie import PydanticObjectId
from pydantic import ConfigDict, Field
from pymongo import IndexModel

from app.core.utils import generate_public_id
from app.models.base import Base
from app.schemas.index import Status


class Operation(Base):
    operation_public_id: str = Field(
        default_factory=lambda: generate_public_id("op"),
        alias="operationPublicId",
    )
    article_id: PydanticObjectId = Field(..., alias="articleId")
    name: str = Field(..., min_length=2, max_length=150)
    code: str | None = Field(default=None, max_length=50)
    department_id: PydanticObjectId = Field(..., alias="departmentId")
    status: Status = Field(default=Status.ACTIVE)
    required_workers: int = Field(
        default=1,
        ge=1,
        alias="requiredWorkers",
    )

    class Settings:
        name = "operations"
        keep_nulls = False
        indexes: ClassVar[list[IndexModel]] = [
            IndexModel([("operationPublicId", 1)], unique=True),
            IndexModel([("articleId", 1)]),
            IndexModel([("articleId", 1), ("name", 1)], unique=True),
            IndexModel(
                [("articleId", 1), ("code", 1)],
                unique=True,
                partialFilterExpression={"code": {"$type": "string"}},
            ),
            IndexModel([("departmentId", 1)]),
            IndexModel([("status", 1)]),
        ]

    model_config = ConfigDict(
        validate_by_name=True,
        validate_by_alias=True,
        arbitrary_types_allowed=True,
    )