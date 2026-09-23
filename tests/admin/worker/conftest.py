from datetime import date

import pytest
from beanie import PydanticObjectId

from app.core.utils import get_current_time
from app.models.department import Department
from app.models.worker import Worker
from app.schemas.index import Gender, PoliceVerificationStatus, WorkerStatus
from app.schemas.v1.worker import WorkerResponse


@pytest.fixture
def valid_worker_payload():
    return {
        "name": "Muhammad Ali",
        "cnic": "35202-1234567-1",
        "isForeign": False,
        "dateOfJoining": "2024-01-15",
        "dateOfBirth": "1995-05-20",
        "fatherHusbandName": "Ahmad Ali",
        "departmentPublicId": "dep_test12345678901234567",
        "skill": "Cutting Specialist",
        "contactNumber": "03001234567",
        "gender": Gender.MALE.value,
        "address": "Lahore, Pakistan",
        "policeVerification": PoliceVerificationStatus.NO.value,
        "status": WorkerStatus.ACTIVE.value,
    }


@pytest.fixture
def sample_department_document():
    return Department(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f99"),
        department_public_id="dep_test12345678901234567",
        name="Assembly",
    )


@pytest.fixture
def sample_worker_document():
    now = get_current_time()
    return Worker(
        id=PydanticObjectId("60c72b2f9b1d8b2a3c8e4f88"),
        worker_public_id="wor_test12345678901234567",
        name="Muhammad Ali",
        cnic="3520212345671",
        is_foreign=False,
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
        created_at=now,
        updated_at=now,
    )


@pytest.fixture
def sample_worker_response(sample_worker_document):
    return WorkerResponse(
        worker_public_id=sample_worker_document.worker_public_id,
        name=sample_worker_document.name,
        cnic=sample_worker_document.cnic,
        formatted_cnic="35202-1234567-1",
        is_foreign=sample_worker_document.is_foreign,
        date_of_joining=sample_worker_document.date_of_joining,
        date_of_birth=sample_worker_document.date_of_birth,
        father_husband_name=sample_worker_document.father_husband_name,
        department_public_id="dep_test12345678901234567",
        department_name="Assembly",
        skill=sample_worker_document.skill,
        contact_number=sample_worker_document.contact_number,
        gender=sample_worker_document.gender,
        address=sample_worker_document.address,
        police_verification=sample_worker_document.police_verification,
        status=sample_worker_document.status,
        created_at=sample_worker_document.created_at,
        updated_at=sample_worker_document.updated_at,
    )