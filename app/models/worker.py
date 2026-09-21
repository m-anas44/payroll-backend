import re
from datetime import date
from typing import ClassVar

from beanie import PydanticObjectId
from pydantic import ConfigDict, Field, model_validator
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

    # Stored clean without symbols/dashes
    cnic: str = Field(
        ...,
        min_length=5,
        max_length=30,
    )

    is_foreign: bool = Field(
        default=False,
        alias="isForeign",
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

    @model_validator(mode="after")
    def validate_worker_identification(self) -> "Worker":
        cleaned = re.sub(r"[-\s/.]", "", self.cnic.strip()).upper()

        if not self.is_foreign:
            # Domestic worker: Strict 13-digit Pakistani CNIC rule
            if not (len(cleaned) == 13 and cleaned.isdigit()):
                raise ValueError(
                    f"Invalid Pakistani CNIC '{self.cnic}'. Domestic worker CNIC must be exactly 13 digits."
                )
        else:
            # Foreign worker: Universal Passport / Foreign ID
            if not re.match(r"^[A-Z0-9]{5,30}$", cleaned):
                raise ValueError(
                    f"Invalid foreign identification '{self.cnic}'. Must be 5 to 30 alphanumeric characters."
                )

        self.cnic = cleaned
        return self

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
                [("departmentId", 1), ("status", 1)],
            ),
            IndexModel(
                [("status", 1)],
            ),
            IndexModel(
                [("name", 1)],
            ),
        ]

    model_config = ConfigDict(
        populate_by_name=True,
        validate_by_name=True,
        validate_by_alias=True,
        arbitrary_types_allowed=True,
    )