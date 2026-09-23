from datetime import date
from typing import ClassVar

from beanie import PydanticObjectId
from pydantic import ConfigDict, Field, model_validator
from pymongo import IndexModel

from app.core.utils import generate_public_id, normalize_cnic, normalize_contact_number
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

    name: str = Field(..., min_length=2, max_length=150)
    cnic: str = Field(..., min_length=5, max_length=30)
    is_foreign: bool = Field(default=False, alias="isForeign")
    date_of_joining: date = Field(..., alias="dateOfJoining")
    date_of_birth: date | None = Field(default=None, alias="dateOfBirth")
    father_husband_name: str | None = Field(default=None, alias="fatherHusbandName", max_length=150)
    department_id: PydanticObjectId = Field(..., alias="departmentId")
    skill: str | None = Field(default=None, max_length=150)
    contact_number: str | None = Field(default=None, alias="contactNumber", max_length=30)
    gender: Gender | None = Field(default=None)
    address: str | None = Field(default=None, max_length=500)
    police_verification: PoliceVerificationStatus = Field(
        default=PoliceVerificationStatus.NO,
        alias="policeVerification",
    )
    status: WorkerStatus = Field(default=WorkerStatus.ACTIVE)

    @model_validator(mode="after")
    def validate_and_normalize_fields(self) -> "Worker":
        cleaned_cnic = normalize_cnic(self.cnic, self.is_foreign)
        cleaned_phone = normalize_contact_number(self.contact_number, self.is_foreign)

        if self.cnic != cleaned_cnic:
            object.__setattr__(self, "cnic", cleaned_cnic)

        if self.contact_number != cleaned_phone:
            object.__setattr__(self, "contact_number", cleaned_phone)

        return self

    class Settings:
        name = "workers"
        keep_nulls = False

        indexes: ClassVar[list[IndexModel]] = [
            IndexModel([("workerPublicId", 1)], unique=True),
            IndexModel([("cnic", 1)], unique=True),
            IndexModel([("contactNumber", 1)], sparse=True),
            IndexModel([("departmentId", 1), ("status", 1)]),
            IndexModel([("status", 1)]),
            IndexModel([("name", 1)]),
        ]

    model_config = ConfigDict(
        populate_by_name=True,
        validate_by_name=True,
        validate_by_alias=True,
        arbitrary_types_allowed=True,
        validate_assignment=True,
    )