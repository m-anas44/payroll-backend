from datetime import datetime, timezone
from typing import Optional, Dict
from beanie import PydanticObjectId
from fastapi import HTTPException, status

from app.models.worker import Worker
from app.models.department import Department
from app.repository.v1.worker_repository import worker_repository
from app.repository.v1.department_repository import department_repository
from app.schemas.v1.worker import (
    WorkerCreateRequest,
    WorkerUpdateRequest,
    WorkerResponse,
    WorkerListResponse,
)
from app.schemas.index import WorkerStatus, PoliceVerificationStatus


class WorkerService:
    async def _get_worker_model(self, worker_id: str) -> Worker:
        if not PydanticObjectId.is_valid(worker_id):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid worker ID format.",
            )

        worker = await worker_repository.get_worker_by_id(PydanticObjectId(worker_id))
        if not worker:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Worker not found.",
            )
        return worker

    def _to_response(self, worker: Worker, department_name: Optional[str] = None) -> WorkerResponse:
        return WorkerResponse(
            _id=str(worker.id),
            name=worker.name,
            cnic=worker.cnic,
            dateOfJoining=worker.date_of_joining,
            dateOfBirth=worker.date_of_birth,
            fatherHusbandName=worker.father_husband_name,
            departmentId=str(worker.department_id),
            departmentName=department_name,
            skill=worker.skill,
            contactNumber=worker.contact_number,
            gender=worker.gender,
            address=worker.address,
            policeVerification=worker.police_verification,
            status=worker.status,
            createdAt=worker.created_at,
            updatedAt=worker.updated_at,
        )

    async def create_worker(self, payload: WorkerCreateRequest) -> WorkerResponse:
        # Check duplicate CNIC
        existing_cnic = await worker_repository.get_worker_by_cnic(payload.cnic)
        if existing_cnic:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Worker with CNIC '{payload.cnic}' already exists.",
            )

        # Validate department existence
        department = await department_repository.get_department_by_id(payload.department_id)
        if not department:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Department with ID '{payload.department_id}' does not exist.",
            )

        worker = Worker(
            name=payload.name,
            cnic=payload.cnic,
            date_of_joining=payload.date_of_joining,
            date_of_birth=payload.date_of_birth,
            father_husband_name=payload.father_husband_name,
            department_id=payload.department_id,
            skill=payload.skill,
            contact_number=payload.contact_number,
            gender=payload.gender,
            address=payload.address,
            police_verification=payload.police_verification or PoliceVerificationStatus.NO,
            status=payload.status or WorkerStatus.ACTIVE,
        )

        saved = await worker_repository.create_worker(worker)
        return self._to_response(saved)

    async def get_workers(
        self,
        status_filter: Optional[WorkerStatus] = None,
        department_id: Optional[str] = None,
        police_verification: Optional[PoliceVerificationStatus] = None,
        search: Optional[str] = None,
        page: int = 1,
        limit: int = 10,
    ) -> WorkerListResponse:
        page = max(1, page)
        limit = max(1, min(100, limit))
        skip = (page - 1) * limit

        parsed_dept_id = None
        if department_id:
            if not PydanticObjectId.is_valid(department_id):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid department ID format.",
                )
            parsed_dept_id = PydanticObjectId(department_id)

        items = await worker_repository.get_workers(
            status=status_filter,
            department_id=parsed_dept_id,
            police_verification=police_verification,
            search=search,
            skip=skip,
            limit=limit,
        )
        total = await worker_repository.count_workers(
            status=status_filter,
            department_id=parsed_dept_id,
            police_verification=police_verification,
            search=search,
        )

        # Batch-fetch department names for the retrieved page of workers
        dept_map: Dict[str, str] = {}
        unique_dept_ids = list({item.department_id for item in items if item.department_id})

        if unique_dept_ids:
            departments = await Department.find(
                {"_id": {"$in": unique_dept_ids}}
            ).to_list()
            dept_map = {str(dept.id): dept.name for dept in departments}

        return WorkerListResponse(
            total=total,
            page=page,
            limit=limit,
            items=[
                self._to_response(
                    item, 
                    department_name=dept_map.get(str(item.department_id))
                )
                for item in items
            ],
        )

    async def get_worker_by_id(self, worker_id: str) -> WorkerResponse:
        worker = await self._get_worker_model(worker_id)
        return self._to_response(worker)

    async def update_worker(
        self,
        worker_id: str,
        payload: WorkerUpdateRequest,
    ) -> WorkerResponse:
        worker = await self._get_worker_model(worker_id)

        # Validate duplicate CNIC if changing
        if payload.cnic and payload.cnic != worker.cnic:
            existing_cnic = await worker_repository.get_worker_by_cnic(payload.cnic)
            if existing_cnic and str(existing_cnic.id) != str(worker.id):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Worker with CNIC '{payload.cnic}' already exists.",
                )
            worker.cnic = payload.cnic

        # Validate department if changing
        if payload.department_id and payload.department_id != worker.department_id:
            dept = await department_repository.get_department_by_id(payload.department_id)
            if not dept:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Department with ID '{payload.department_id}' does not exist.",
                )
            worker.department_id = payload.department_id

        if payload.name is not None:
            worker.name = payload.name
        if payload.date_of_joining is not None:
            worker.date_of_joining = payload.date_of_joining
        if payload.date_of_birth is not None:
            worker.date_of_birth = payload.date_of_birth
        if payload.father_husband_name is not None:
            worker.father_husband_name = payload.father_husband_name
        if payload.skill is not None:
            worker.skill = payload.skill
        if payload.contact_number is not None:
            worker.contact_number = payload.contact_number
        if payload.gender is not None:
            worker.gender = payload.gender
        if payload.address is not None:
            worker.address = payload.address
        if payload.police_verification is not None:
            worker.police_verification = payload.police_verification
        if payload.status is not None:
            worker.status = payload.status

        worker.updated_at = datetime.now(timezone.utc)
        updated_worker = await worker_repository.update_worker(worker)

        return self._to_response(updated_worker)

    async def delete_worker(self, worker_id: str) -> dict:
        worker = await self._get_worker_model(worker_id)
        await worker_repository.delete_worker(worker)
        return {"message": f"Worker '{worker.name}' deleted successfully."}

worker_service = WorkerService()