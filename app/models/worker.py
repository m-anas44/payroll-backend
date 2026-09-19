from datetime import date
from typing import ClassVar

from beanie import PydanticObjectId
from pydantic import ConfigDict, Field
from pymongo import IndexModel

from app.core.utils import generate_public_id
from app.models.base import Base
from app.schemas.index import (
    Gender,
    PoliceVerificationStatus,
    WorkerStatus,
)


class Worker(Base):
    worker_public_id: str = Field(
        default_factory=lambda: generate_public_id("wor"),
        alias="workerPublicId",
    )

    name: str = Field(
        ...,
        min_length=2,
        max_length=150,
    )

    cnic: str = Field(
        ...,
        min_length=5,
        max_length=30,
    )

    date_of_joining: date = Field(
        ...,
        alias="dateOfJoining",
    )

    date_of_birth: date | None = Field(
        default=None,
        alias="dateOfBirth",
    )

    father_husband_name: str | None = Field(
        default=None,
        alias="fatherHusbandName",
        max_length=150,
    )

    department_id: PydanticObjectId = Field(
        ...,
        alias="departmentId",
    )

    skill: str | None = Field(
        default=None,
        max_length=150,
    )

    contact_number: str | None = Field(
        default=None,
        alias="contactNumber",
        max_length=30,
    )

    gender: Gender | None = Field(
        default=None,
    )

    address: str | None = Field(
        default=None,
        max_length=500,
    )

    police_verification: PoliceVerificationStatus = Field(
        default=PoliceVerificationStatus.NO,
        alias="policeVerification",
    )

    status: WorkerStatus = Field(
        default=WorkerStatus.ACTIVE,
    )

    class Settings:
        name = "workers"
        keep_nulls = False

        indexes: ClassVar[list[IndexModel]] = [
            IndexModel(
                [("workerPublicId", 1)],
                unique=True,
            ),
            IndexModel(
                [("cnic", 1)],
                unique=True,
            ),
            IndexModel(
                [("departmentId", 1)],
            ),
            IndexModel(
                [("status", 1)],
            ),
            IndexModel(
                [("name", 1)],
            ),
        ]

    model_config = ConfigDict(
        validate_by_name=True,
        validate_by_alias=True,
        arbitrary_types_allowed=True,
    )
