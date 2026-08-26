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
            IndexModel([("department_id", 1)]),
            # Prevent duplicate operation names within the SAME department
            IndexModel(
                [("department_id", 1), ("name", 1)],
                unique=True,
            ),
        ]

    model_config = ConfigDict(
        validate_by_name=True,
        validate_by_alias=True,
        arbitrary_types_allowed=True,
    )