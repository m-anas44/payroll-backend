from typing import Optional

from pydantic import Field, ConfigDict
from pymongo import IndexModel

from app.models.base import Base
from app.schemas.index import Status

from app.models.base import Base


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

    description: Optional[str] = Field(
        default=None,
        max_length=500,
    )

    status: Status = Field(
        default=Status.ACTIVE,
    )

    class Settings:
        name = "operations"
        keep_nulls = False

        indexes = [
            IndexModel(
                [("name", 1)],
                unique=True,
            ),
            IndexModel(
                [("code", 1)],
                unique=True,
                sparse=True,
            ),
        ]

    model_config = ConfigDict(
        validate_by_name=True,
        validate_by_alias=True,
        arbitrary_types_allowed=True,
    )