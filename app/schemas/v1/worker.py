import re
from datetime import date, datetime

from pydantic import ConfigDict, Field, model_validator

from app.schemas.base import CamelModel
from app.schemas.index import (
    Gender,
    PoliceVerificationStatus,
    WorkerStatus,
)


def format_display_id(val: str | None) -> str:
    """Formats 13-digit Pakistani CNIC as XXXXX-XXXXXXX-X for UI/PDF presentation."""
    if not val:
        return ""
    if len(val) == 13 and val.isdigit():
        return f"{val[:5]}-{val[5:12]}-{val[12:]}"
    return val


def sanitize_id_string(val: str) -> str:
    return re.sub(r"[-\s/.]", "", val.strip()).upper()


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
    def validate_cnic(self) -> "WorkerCreateRequest":
        cleaned = sanitize_id_string(self.cnic)
        if not self.is_foreign:
            if not (len(cleaned) == 13 and cleaned.isdigit()):
                raise ValueError("Pakistani CNIC must be exactly 13 numeric digits.")
        else:
            if not re.match(r"^[A-Z0-9]{5,30}$", cleaned):
                raise ValueError("Foreign ID/Passport must be 5 to 30 alphanumeric characters.")
        self.cnic = cleaned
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
    def validate_update_cnic(self) -> "WorkerUpdateRequest":
        if self.cnic is not None:
            self.cnic = sanitize_id_string(self.cnic)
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
    def validate_batch_cnic(self) -> "WorkerBatchItem":
        cleaned = sanitize_id_string(self.cnic)
        if not self.is_foreign:
            if not (len(cleaned) == 13 and cleaned.isdigit()):
                raise ValueError(f"Pakistani CNIC '{self.cnic}' must be exactly 13 digits.")
        else:
            if not re.match(r"^[A-Z0-9]{5,30}$", cleaned):
                raise ValueError(f"Foreign ID '{self.cnic}' must be 5 to 30 alphanumeric characters.")
        self.cnic = cleaned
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