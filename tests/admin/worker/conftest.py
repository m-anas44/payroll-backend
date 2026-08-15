import pytest
from datetime import date, datetime, timezone
from beanie import PydanticObjectId

from app.models.worker import Worker
from app.schemas.v1.worker import WorkerResponse
from app.schemas.index import WorkerStatus, PoliceVerificationStatus, Gender


@pytest.fixture
def valid_worker_payload():
    return {
        "name": "Muhammad Ali",
        "cnic": "35202-1234567-1",
        "dateOfJoining": "2024-01-15",
        "dateOfBirth": "1995-05-20",
        "fatherHusbandName": "Ahmad Ali",
        "departmentId": "60c72b2f9b1d8b2a3c8e4f99",
        "skill": "Cutting Specialist",
        "contactNumber": "03001234567",
        "gender": Gender.MALE.value,
        "address": "Lahore, Pakistan",
        "policeVerification": PoliceVerificationStatus.NO.value,
        "status": WorkerStatus.ACTIVE.value,
    }


@pytest.fixture
def sample_worker_document():
    return Worker(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f88"),
        name="Muhammad Ali",
        cnic="35202-1234567-1",
        date_of_joining=date(2024, 1, 15),
        date_of_birth=date(1995, 5, 20),
        father_husband_name="Ahmad Ali",
        department_id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f99"),
        skill="Cutting Specialist",
        contact_number="03001234567",
        gender=Gender.MALE,
        address="Lahore, Pakistan",
        police_verification=PoliceVerificationStatus.NO,
        status=WorkerStatus.ACTIVE,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def sample_worker_response(sample_worker_document):
    return WorkerResponse(
        _id=str(sample_worker_document.id),
        name=sample_worker_document.name,
        cnic=sample_worker_document.cnic,
        dateOfJoining=sample_worker_document.date_of_joining,
        dateOfBirth=sample_worker_document.date_of_birth,
        fatherHusbandName=sample_worker_document.father_husband_name,
        departmentId=str(sample_worker_document.department_id),
        skill=sample_worker_document.skill,
        contactNumber=sample_worker_document.contact_number,
        gender=sample_worker_document.gender,
        address=sample_worker_document.address,
        policeVerification=sample_worker_document.police_verification,
        status=sample_worker_document.status,
        createdAt=sample_worker_document.created_at,
        updatedAt=sample_worker_document.updated_at,
    )