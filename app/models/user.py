from typing import List

from beanie import PydanticObjectId
from pydantic import Field, ConfigDict
from pymongo import IndexModel

from app.models.base import Base
from app.schemas.index import UserRole, Status


class User(Base):

    name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(
        ...,
        min_length=5,
        max_length=150,
    )
    password_hash: str = Field(
        ...,
        alias="passwordHash",
    )
    role: UserRole = Field(
        ...,
    )
    status: Status = Field(
        default=Status.ACTIVE,
    )
    permissions: List[str] = Field(default_factory=list)
    department_ids: List[PydanticObjectId] = Field(
        default_factory=list,
        alias="departmentIds",
    )

    class Settings:
        name = "users"
        keep_nulls = False

        indexes = [
            IndexModel(
                [("email", 1)],
                unique=True,
            ),
            IndexModel(
                [("role", 1)],
            ),
            IndexModel(
                [("departmentIds", 1)],
            ),
        ]

    model_config = ConfigDict(
        validate_by_name=True,
        validate_by_alias=True,
        arbitrary_types_allowed=True,
    )
