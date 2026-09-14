from datetime import date, datetime

from app.schemas.base import CamelModel
from app.schemas.index import (
    Gender,
    PoliceVerificationStatus,
    WorkerStatus,
)
from beanie import PydanticObjectId
from pydantic import ConfigDict, Field


class WorkerCreateRequest(CamelModel):
    name: str = Field(..., min_length=2, max_length=150)
    cnic: str = Field(..., min_length=5, max_length=30)
    date_of_joining: date = Field(..., alias="dateOfJoining")
    date_of_birth: date | None = Field(default=None, alias="dateOfBirth")
    father_husband_name: str | None = Field(default=None, alias="fatherHusbandName", max_length=150)
    department_id: PydanticObjectId = Field(..., alias="departmentId")
    skill: str | None = Field(default=None, max_length=150)
    contact_number: str | None = Field(default=None, alias="contactNumber", max_length=30)
    gender: Gender | None = Field(default=None)
    address: str | None = Field(default=None, max_length=500)
    police_verification: PoliceVerificationStatus | None = Field(
        default=PoliceVerificationStatus.NO,
        alias="policeVerification",
    )
    status: WorkerStatus | None = Field(
        default=WorkerStatus.ACTIVE,
    )


class WorkerUpdateRequest(CamelModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    cnic: str | None = Field(default=None, min_length=5, max_length=30)
    date_of_joining: date | None = Field(default=None, alias="dateOfJoining")
    date_of_birth: date | None = Field(default=None, alias="dateOfBirth")
    father_husband_name: str | None = Field(default=None, alias="fatherHusbandName", max_length=150)
    department_id: PydanticObjectId | None = Field(default=None, alias="departmentId")
    skill: str | None = Field(default=None, max_length=150)
    contact_number: str | None = Field(default=None, alias="contactNumber", max_length=30)
    gender: Gender | None = Field(default=None)
    address: str | None = Field(default=None, max_length=500)
    police_verification: PoliceVerificationStatus | None = Field(default=None, alias="policeVerification")
    status: WorkerStatus | None = Field(default=None)


class WorkerResponse(CamelModel):
    id: str = Field(..., alias="_id")
    name: str
    cnic: str
    date_of_joining: date = Field(..., alias="dateOfJoining")
    date_of_birth: date | None = Field(default=None, alias="dateOfBirth")
    father_husband_name: str | None = Field(default=None, alias="fatherHusbandName")
    department_id: str = Field(..., alias="departmentId")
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
        serialize_by_alias=True,
    )


class WorkerListResponse(CamelModel):
    total: int
    page: int
    limit: int
    items: list[WorkerResponse]


class WorkerBatchItem(CamelModel):
    name: str = Field(..., min_length=2, max_length=150)
    cnic: str = Field(..., min_length=5, max_length=30)
    date_of_joining: date = Field(..., alias="dateOfJoining")
    department_id: PydanticObjectId = Field(..., alias="departmentId")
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