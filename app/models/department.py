from typing import ClassVar

from pydantic import ConfigDict, Field
from pymongo import IndexModel

from app.core.utils import generate_public_id
from app.models.base import Base
from app.schemas.index import Status


class Department(Base):
    department_public_id: str = Field(
        default_factory=lambda: generate_public_id("dep"),
        alias="departmentPublicId",
    )

    name: str = Field(
        ...,
        min_length=2,
        max_length=100,
    )

    code: str | None = Field(
        default=None,
        max_length=30,
    )

    description: str | None = Field(
        default=None,
        max_length=500,
    )

    status: Status = Field(
        default=Status.ACTIVE,
    )

    class Settings:
        name = "departments"
        keep_nulls = False

        indexes: ClassVar[list[IndexModel]] = [
            IndexModel(
                [("departmentPublicId", 1)],
                unique=True,
            ),
            IndexModel(
                [("name", 1)],
                unique=True,
            ),
            IndexModel(
                [("code", 1)],
                unique=True,
                sparse=True,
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
