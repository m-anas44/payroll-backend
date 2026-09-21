import io
import re
from datetime import date
from typing import Any

import pandas as pd
from beanie.operators import In
from fastapi import HTTPException, UploadFile, status

from app.core.utils import get_current_time
from app.models.department import Department
from app.models.worker import Worker
from app.repository.v1.department_repository import department_repository
from app.repository.v1.worker_repository import worker_repository
from app.schemas.index import PoliceVerificationStatus, WorkerStatus
from app.schemas.v1.worker import (
    SkippedWorkerRecord,
    WorkerBatchCreateRequest,
    WorkerBatchResponse,
    WorkerCreateRequest,
    WorkerListResponse,
    WorkerResponse,
    WorkerUpdateRequest,
    format_display_id,
    sanitize_id_string,
)


class WorkerService:

    async def _get_worker_model(self, identifier: str) -> Worker:
        worker = await worker_repository.get_worker_by_identifier(identifier)
        if not worker:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Worker '{identifier}' not found.",
            )
        return worker

    def _to_response(
        self,
        worker: Worker,
        department_public_id: str = "",
        department_name: str | None = None,
    ) -> WorkerResponse:
        return WorkerResponse(
            worker_public_id=worker.worker_public_id,
            name=worker.name,
            cnic=worker.cnic,
            formatted_cnic=format_display_id(worker.cnic),
            is_foreign=worker.is_foreign,
            date_of_joining=worker.date_of_joining,
            date_of_birth=worker.date_of_birth,
            father_husband_name=worker.father_husband_name,
            department_public_id=department_public_id,
            department_name=department_name,
            skill=worker.skill,
            contact_number=worker.contact_number,
            gender=worker.gender,
            address=worker.address,
            police_verification=worker.police_verification,
            status=worker.status,
            created_at=worker.created_at,
            updated_at=worker.updated_at,
        )

    async def create_worker(self, payload: WorkerCreateRequest) -> WorkerResponse:
        # Check duplicate CNIC
        existing_cnic = await worker_repository.get_worker_by_cnic(payload.cnic)
        if existing_cnic:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Worker with ID/CNIC '{format_display_id(payload.cnic)}' already exists.",
            )

        # Lookup department by its Public ID
        department = await department_repository.get_department_by_public_id(payload.department_public_id)
        if not department:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Department '{payload.department_public_id}' does not exist.",
            )

        # Save worker with MongoDB ObjectId relation only
        worker = Worker(
            name=payload.name.strip(),
            cnic=payload.cnic,
            is_foreign=payload.is_foreign,
            date_of_joining=payload.date_of_joining,
            date_of_birth=payload.date_of_birth,
            father_husband_name=payload.father_husband_name,
            department_id=department.id,  # Storing Mongo ObjectId
            skill=payload.skill,
            contact_number=payload.contact_number,
            gender=payload.gender,
            address=payload.address,
            police_verification=payload.police_verification or PoliceVerificationStatus.NO,
            status=payload.status or WorkerStatus.ACTIVE,
        )

        saved = await worker_repository.create_worker(worker)
        return self._to_response(
            saved,
            department_public_id=department.department_public_id,
            department_name=department.name,
        )

    async def create_workers_batch(
        self, payload: WorkerBatchCreateRequest
    ) -> WorkerBatchResponse:
        batch_cnics = [item.cnic for item in payload.workers]

        # 1. Batch check existing CNICs
        existing_workers = await Worker.find(In(Worker.cnic, batch_cnics)).to_list()
        existing_cnics = {w.cnic for w in existing_workers}

        # 2. Batch validate department public IDs
        dept_public_ids = list({item.department_public_id for item in payload.workers})
        departments = await department_repository.get_departments_by_public_ids(dept_public_ids)
        dept_map = {d.department_public_id: d for d in departments}

        to_insert: list[Worker] = []
        skipped: list[SkippedWorkerRecord] = []
        seen_in_batch: set[str] = set()

        for item in payload.workers:
            # Validate department
            dept = dept_map.get(item.department_public_id)
            if not dept:
                skipped.append(
                    SkippedWorkerRecord(
                        cnic=format_display_id(item.cnic),
                        name=item.name,
                        reason=f"Department '{item.department_public_id}' does not exist.",
                    )
                )
                continue

            # Check DB duplicates
            if item.cnic in existing_cnics:
                skipped.append(
                    SkippedWorkerRecord(
                        cnic=format_display_id(item.cnic),
                        name=item.name,
                        reason="ID/CNIC already registered in system.",
                    )
                )
                continue

            # Check duplicates within batch payload
            if item.cnic in seen_in_batch:
                skipped.append(
                    SkippedWorkerRecord(
                        cnic=format_display_id(item.cnic),
                        name=item.name,
                        reason="Duplicate ID/CNIC within import payload.",
                    )
                )
                continue

            seen_in_batch.add(item.cnic)

            worker_doc = Worker(
                name=item.name.strip(),
                cnic=item.cnic,
                is_foreign=item.is_foreign,
                date_of_joining=item.date_of_joining,
                department_id=dept.id,  # Mongo ObjectId relation
                date_of_birth=item.date_of_birth,
                father_husband_name=item.father_husband_name,
                skill=item.skill,
                contact_number=item.contact_number,
                gender=item.gender,
                address=item.address,
                police_verification=item.police_verification,
                status=item.status,
            )
            to_insert.append(worker_doc)

        if to_insert:
            await Worker.insert_many(to_insert)

        return WorkerBatchResponse(
            totalSubmitted=len(payload.workers),
            totalCreated=len(to_insert),
            totalSkipped=len(skipped),
            skippedRecords=skipped,
        )

    async def get_workers(
        self,
        status_filter: WorkerStatus | None = None,
        department_public_id: str | None = None,
        police_verification: PoliceVerificationStatus | None = None,
        search: str | None = None,
        page: int = 1,
        limit: int = 10,
    ) -> WorkerListResponse:
        page = max(1, page)
        limit = max(1, min(100, limit))
        skip = (page - 1) * limit

        # If filtered by departmentPublicId, resolve to MongoDB ObjectId for query
        dept_oid = None
        if department_public_id:
            dept = await department_repository.get_department_by_public_id(department_public_id)
            if not dept:
                return WorkerListResponse(total=0, page=page, limit=limit, items=[])
            dept_oid = dept.id

        items = await worker_repository.get_workers(
            status=status_filter,
            department_id=dept_oid,
            police_verification=police_verification,
            search=search,
            skip=skip,
            limit=limit,
        )
        total = await worker_repository.count_workers(
            status=status_filter,
            department_id=dept_oid,
            police_verification=police_verification,
            search=search,
        )

        # Batch resolve department details using MongoDB ObjectIds
        dept_ids = list({item.department_id for item in items if item.department_id})
        dept_map: dict[Any, Department] = {}
        if dept_ids:
            departments = await department_repository.get_departments_by_ids(dept_ids)
            dept_map = {d.id: d for d in departments}

        return WorkerListResponse(
            total=total,
            page=page,
            limit=limit,
            items=[
                self._to_response(
                    item,
                    department_public_id=dept_map[item.department_id].department_public_id
                    if item.department_id in dept_map else "",
                    department_name=dept_map[item.department_id].name
                    if item.department_id in dept_map else None,
                )
                for item in items
            ],
        )

    async def get_worker_by_id(self, worker_identifier: str) -> WorkerResponse:
        worker = await self._get_worker_model(worker_identifier)
        dept = await department_repository.get_department_by_id(worker.department_id)
        return self._to_response(
            worker,
            department_public_id=dept.department_public_id if dept else "",
            department_name=dept.name if dept else None,
        )

    async def update_worker(
        self,
        worker_identifier: str,
        payload: WorkerUpdateRequest,
    ) -> WorkerResponse:
        worker = await self._get_worker_model(worker_identifier)

        # Validate ID/CNIC update
        target_is_foreign = payload.is_foreign if payload.is_foreign is not None else worker.is_foreign
        target_cnic = payload.cnic if payload.cnic is not None else worker.cnic

        if payload.cnic is not None or payload.is_foreign is not None:
            if not target_is_foreign:
                if not (len(target_cnic) == 13 and target_cnic.isdigit()):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Pakistani CNIC must be exactly 13 digits.",
                    )
            else:
                if not re.match(r"^[A-Z0-9]{5,30}$", target_cnic):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Foreign ID/Passport must be 5 to 30 alphanumeric characters.",
                    )

            if target_cnic != worker.cnic:
                existing_cnic = await worker_repository.get_worker_by_cnic(target_cnic)
                if existing_cnic and existing_cnic.worker_public_id != worker.worker_public_id:
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail=f"Worker with ID '{format_display_id(target_cnic)}' already exists.",
                    )
                worker.cnic = target_cnic

            worker.is_foreign = target_is_foreign

        # Department update by Public ID -> save MongoDB ObjectId
        if payload.department_public_id:
            dept = await department_repository.get_department_by_public_id(payload.department_public_id)
            if not dept or dept.id is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Department '{payload.department_public_id}' does not exist.",
                )
            worker.department_id = dept.id

        if payload.name is not None:
            worker.name = payload.name.strip()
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

        worker.updated_at = get_current_time()
        updated_worker = await worker_repository.update_worker(worker)

        dept = await department_repository.get_department_by_id(updated_worker.department_id)
        return self._to_response(
            updated_worker,
            department_public_id=dept.department_public_id if dept else "",
            department_name=dept.name if dept else None,
        )

    async def delete_worker(self, worker_identifier: str) -> dict[str, str]:
        worker = await self._get_worker_model(worker_identifier)
        await worker_repository.delete_worker(worker)
        return {"message": f"Worker '{worker.name}' deleted successfully."}


worker_service = WorkerService()