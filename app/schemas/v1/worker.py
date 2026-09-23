import re
from datetime import date, datetime

from pydantic import ConfigDict, Field, model_validator

from app.core.utils import normalize_cnic, normalize_contact_number
from app.schemas.base import CamelModel
from app.schemas.index import (
    Gender,
    PoliceVerificationStatus,
    WorkerStatus,
)


class WorkerCreateRequest(CamelModel):
    name: str = Field(..., min_length=2, max_length=150)
    cnic: str = Field(..., min_length=5, max_length=30)
    is_foreign: bool = Field(default=False, alias="isForeign")
    date_of_joining: date = Field(..., alias="dateOfJoining")
    date_of_birth: date | None = Field(default=None, alias="dateOfBirth")
    father_husband_name: str | None = Field(default=None, alias="fatherHusbandName", max_length=150)
    department_public_id: str = Field(..., alias="departmentPublicId")
    skill: str | None = Field(default=None, max_length=150)
    contact_number: str | None = Field(default=None, alias="contactNumber", max_length=30)
    gender: Gender | None = Field(default=None)
    address: str | None = Field(default=None, max_length=500)
    police_verification: PoliceVerificationStatus | None = Field(
        default=PoliceVerificationStatus.NO,
        alias="policeVerification",
    )
    status: WorkerStatus | None = Field(default=WorkerStatus.ACTIVE)

    @model_validator(mode="after")
    def validate_fields(self) -> "WorkerCreateRequest":
        self.cnic = normalize_cnic(self.cnic, self.is_foreign)
        self.contact_number = normalize_contact_number(self.contact_number, self.is_foreign)
        return self


class WorkerUpdateRequest(CamelModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    cnic: str | None = Field(default=None, min_length=5, max_length=30)
    is_foreign: bool | None = Field(default=None, alias="isForeign")
    date_of_joining: date | None = Field(default=None, alias="dateOfJoining")
    date_of_birth: date | None = Field(default=None, alias="dateOfBirth")
    father_husband_name: str | None = Field(default=None, alias="fatherHusbandName", max_length=150)
    department_public_id: str | None = Field(default=None, alias="departmentPublicId")
    skill: str | None = Field(default=None, max_length=150)
    contact_number: str | None = Field(default=None, alias="contactNumber", max_length=30)
    gender: Gender | None = Field(default=None)
    address: str | None = Field(default=None, max_length=500)
    police_verification: PoliceVerificationStatus | None = Field(default=None, alias="policeVerification")
    status: WorkerStatus | None = Field(default=None)

    @model_validator(mode="after")
    def validate_fields(self) -> "WorkerUpdateRequest":
        is_foreign = self.is_foreign or False
        if self.cnic is not None:
            self.cnic = normalize_cnic(self.cnic, is_foreign)
        if self.contact_number is not None:
            self.contact_number = normalize_contact_number(self.contact_number, is_foreign)
        return self


class WorkerResponse(CamelModel):
    worker_public_id: str = Field(..., alias="workerPublicId")
    name: str
    cnic: str
    formatted_cnic: str = Field(..., alias="formattedCnic")
    is_foreign: bool = Field(..., alias="isForeign")
    date_of_joining: date = Field(..., alias="dateOfJoining")
    date_of_birth: date | None = Field(default=None, alias="dateOfBirth")
    father_husband_name: str | None = Field(default=None, alias="fatherHusbandName")
    department_public_id: str = Field(..., alias="departmentPublicId")
    department_name: str | None = Field(default=None, alias="departmentName")
    skill: str | None = None
    contact_number: str | None = Field(default=None, alias="contactNumber")
    gender: Gender | None = None
    address: str | None = None
    police_verification: PoliceVerificationStatus = Field(..., alias="policeVerification")
    status: WorkerStatus
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
    )


class WorkerListResponse(CamelModel):
    total: int
    page: int
    limit: int
    items: list[WorkerResponse]


class WorkerBatchItem(CamelModel):
    name: str = Field(..., min_length=2, max_length=150)
    cnic: str = Field(..., min_length=5, max_length=30)
    is_foreign: bool = Field(default=False, alias="isForeign")
    date_of_joining: date = Field(..., alias="dateOfJoining")
    department_public_id: str = Field(..., alias="departmentPublicId")
    date_of_birth: date | None = Field(default=None, alias="dateOfBirth")
    father_husband_name: str | None = Field(default=None, alias="fatherHusbandName", max_length=150)
    skill: str | None = Field(default=None, max_length=150)
    contact_number: str | None = Field(default=None, alias="contactNumber", max_length=30)
    gender: Gender | None = None
    address: str | None = Field(default=None, max_length=500)
    police_verification: PoliceVerificationStatus = Field(
        default=PoliceVerificationStatus.NO,
        alias="policeVerification",
    )
    status: WorkerStatus = Field(default=WorkerStatus.ACTIVE)

    @model_validator(mode="after")
    def validate_fields(self) -> "WorkerBatchItem":
        self.cnic = normalize_cnic(self.cnic, self.is_foreign)
        self.contact_number = normalize_contact_number(self.contact_number, self.is_foreign)
        return self


class WorkerBatchCreateRequest(CamelModel):
    workers: list[WorkerBatchItem] = Field(..., min_length=1)


class SkippedWorkerRecord(CamelModel):
    cnic: str
    name: str
    reason: str


class WorkerBatchResponse(CamelModel):
    total_submitted: int = Field(..., alias="totalSubmitted")
    total_created: int = Field(..., alias="totalCreated")
    total_skipped: int = Field(..., alias="totalSkipped")
    skipped_records: list[SkippedWorkerRecord] = Field(default_factory=list, alias="skippedRecords")


class WorkerExportPdfResponse(CamelModel):
    filename: str
    content_type: str = Field(default="application/pdf", alias="contentType")
    file_base64: str = Field(..., alias="fileBase64")