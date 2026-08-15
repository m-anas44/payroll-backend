from datetime import date, datetime
from typing import Optional, List
from beanie import PydanticObjectId
from pydantic import BaseModel, Field, ConfigDict

from app.schemas.index import (
    Gender,
    PoliceVerificationStatus,
    WorkerStatus,
)


class WorkerCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    cnic: str = Field(..., min_length=5, max_length=30)
    date_of_joining: date = Field(..., alias="dateOfJoining")
    date_of_birth: Optional[date] = Field(default=None, alias="dateOfBirth")
    father_husband_name: Optional[str] = Field(default=None, alias="fatherHusbandName", max_length=150)
    department_id: PydanticObjectId = Field(..., alias="departmentId")
    skill: Optional[str] = Field(default=None, max_length=150)
    contact_number: Optional[str] = Field(default=None, alias="contactNumber", max_length=30)
    gender: Optional[Gender] = Field(default=None)
    address: Optional[str] = Field(default=None, max_length=500)
    police_verification: Optional[PoliceVerificationStatus] = Field(
        default=PoliceVerificationStatus.NO,
        alias="policeVerification",
    )
    status: Optional[WorkerStatus] = Field(
        default=WorkerStatus.ACTIVE,
    )

    model_config = ConfigDict(populate_by_name=True)


class WorkerUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    cnic: Optional[str] = Field(default=None, min_length=5, max_length=30)
    date_of_joining: Optional[date] = Field(default=None, alias="dateOfJoining")
    date_of_birth: Optional[date] = Field(default=None, alias="dateOfBirth")
    father_husband_name: Optional[str] = Field(default=None, alias="fatherHusbandName", max_length=150)
    department_id: Optional[PydanticObjectId] = Field(default=None, alias="departmentId")
    skill: Optional[str] = Field(default=None, max_length=150)
    contact_number: Optional[str] = Field(default=None, alias="contactNumber", max_length=30)
    gender: Optional[Gender] = Field(default=None)
    address: Optional[str] = Field(default=None, max_length=500)
    police_verification: Optional[PoliceVerificationStatus] = Field(default=None, alias="policeVerification")
    status: Optional[WorkerStatus] = Field(default=None)

    model_config = ConfigDict(populate_by_name=True)


class WorkerResponse(BaseModel):
    id: str = Field(..., alias="_id")
    name: str
    cnic: str
    date_of_joining: date = Field(..., alias="dateOfJoining")
    date_of_birth: Optional[date] = Field(default=None, alias="dateOfBirth")
    father_husband_name: Optional[str] = Field(default=None, alias="fatherHusbandName")
    department_id: str = Field(..., alias="departmentId")
    department_name: Optional[str] = Field(default=None, alias="departmentName")
    skill: Optional[str] = None
    contact_number: Optional[str] = Field(default=None, alias="contactNumber")
    gender: Optional[Gender] = None
    address: Optional[str] = None
    police_verification: PoliceVerificationStatus = Field(..., alias="policeVerification")
    status: WorkerStatus
    created_at: datetime = Field(..., alias="createdAt")
    updated_at: datetime = Field(..., alias="updatedAt")

    model_config = ConfigDict(
        from_attributes=True,
        populate_by_name=True,
        serialize_by_alias=True,
    )


class WorkerListResponse(BaseModel):
    total: int
    page: int
    limit: int
    items: List[WorkerResponse]