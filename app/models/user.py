from typing import ClassVar

from beanie import PydanticObjectId
from pydantic import ConfigDict, Field, field_validator
from pymongo import IndexModel

from app.core.utils import generate_public_id
from app.models.base import Base
from app.schemas.index import Status, UserRole


class User(Base):
    user_public_id: str = Field(
        default_factory=lambda: generate_public_id("usr"),
        alias="userPublicId",
    )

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

    department_ids: list[PydanticObjectId] = Field(
        default_factory=list,
        alias="departmentIds",
    )

    # Tracks active refresh token to enforce single-use rotation and replay prevention
    current_refresh_jti: str | None = Field(
        default=None,
        alias="currentRefreshJti",
    )

    @field_validator("email")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        cleaned = v.strip().lower()
        if "@" not in cleaned or "." not in cleaned:
            raise ValueError("Invalid email address format.")
        return cleaned

    @property
    def is_active(self) -> bool:
        return self.status == Status.ACTIVE

    @property
    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN

    class Settings:
        name = "users"
        keep_nulls = False

        indexes: ClassVar[list[IndexModel]] = [
            IndexModel(
                [("userPublicId", 1)],
                unique=True,
                partialFilterExpression={"userPublicId": {"$type": "string"}},
            ),
            IndexModel([("email", 1)], unique=True),
            IndexModel([("role", 1)]),
            IndexModel([("status", 1)]),
            IndexModel([("currentRefreshJti", 1)], sparse=True),
        ]

    model_config = ConfigDict(
        populate_by_name=True,
        validate_by_name=True,
        validate_by_alias=True,
        arbitrary_types_allowed=True,
        validate_assignment=True,
    )