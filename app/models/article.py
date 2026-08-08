from typing import Optional, List

from pydantic import Field, ConfigDict
from pymongo import IndexModel

from app.models.base import Base
from app.schemas.index import Status


class Article(Base):

    article_number: str = Field(
        ...,
        alias="articleNumber",
        min_length=1,
        max_length=100,
    )

    name: Optional[str] = Field(
        default=None,
        max_length=150,
    )

    description: Optional[str] = Field(
        default=None,
        max_length=500,
    )

    status: Status = Field(
        default=Status.ACTIVE,
    )

    class Settings:
        name = "articles"
        keep_nulls = False

        indexes = [
            IndexModel(
                [("articleNumber", 1)],
                unique=True,
            ),
            IndexModel(
                [("status", 1)],
            ),
        ]

    model_config = ConfigDict(
        validate_by_name=True,
        validate_by_alias=True,
        arbitrary_types_allowed=True,
    )
