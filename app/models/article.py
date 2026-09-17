from typing import ClassVar

from pydantic import ConfigDict, Field
from pymongo import IndexModel

from app.core.utils import generate_public_id
from app.models.base import Base
from app.schemas.index import Status
from app.schemas.v1.article import ArticleOperation


class Article(Base):
    article_public_id: str = Field(
        default_factory=lambda: generate_public_id("art"),
        alias="articlePublicId",
    )
    article_number: str = Field(
        ...,
        alias="articleNumber",
        min_length=1,
        max_length=100,
    )
    name: str | None = Field(default=None, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    status: Status = Field(default=Status.ACTIVE)

    operations: list[ArticleOperation] = Field(
        default_factory=list,
        alias="operations",
    )

    class Settings:
        name = "articles"
        keep_nulls = False
        indexes: ClassVar[list[IndexModel]] = [
            IndexModel([("articlePublicId", 1)], unique=True),
            IndexModel([("articleNumber", 1)], unique=True),
            IndexModel([("status", 1)]),
            IndexModel([("operations.operationId", 1)]),
        ]

    model_config = ConfigDict(
        validate_by_name=True,
        validate_by_alias=True,
        arbitrary_types_allowed=True,
    )