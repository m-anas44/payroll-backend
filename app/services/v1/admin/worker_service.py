import io
from datetime import datetime, timezone
from typing import Any

import pandas as pd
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
)
from beanie import PydanticObjectId
from beanie.operators import In
from fastapi import HTTPException, UploadFile, status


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

    def _to_response(self, worker: Worker, department_name: str | None = None) -> WorkerResponse:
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
        existing_cnic = await worker_repository.get_worker_by_cnic(payload.cnic)
        if existing_cnic:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Worker with CNIC '{payload.cnic}' already exists.",
            )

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

    async def create_workers_batch(
        self, payload: WorkerBatchCreateRequest
    ) -> WorkerBatchResponse:
        batch_cnics = [item.cnic for item in payload.workers]

        # 1. Single database query to check existing duplicates
        existing_workers = await Worker.find(In(Worker.cnic, batch_cnics)).to_list()
        existing_cnics = {w.cnic for w in existing_workers}

        to_insert: list[Worker] = []
        skipped: list[SkippedWorkerRecord] = []
        seen_in_batch: set[str] = set()

        for item in payload.workers:
            # Check DB duplicates
            if item.cnic in existing_cnics:
                skipped.append(
                    SkippedWorkerRecord(
                        cnic=item.cnic,
                        name=item.name,
                        reason="CNIC already registered in system.",
                    )
                )
                continue

            # Check intra-payload duplicates
            if item.cnic in seen_in_batch:
                skipped.append(
                    SkippedWorkerRecord(
                        cnic=item.cnic,
                        name=item.name,
                        reason="Duplicate CNIC within import file.",
                    )
                )
                continue

            seen_in_batch.add(item.cnic)

            worker_doc = Worker(
                name=item.name,
                cnic=item.cnic,
                date_of_joining=item.date_of_joining,
                department_id=item.department_id,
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

        # 2. Bulk insert verified documents
        if to_insert:
            await Worker.insert_many(to_insert)

        return WorkerBatchResponse(
            totalSubmitted=len(payload.workers),
            totalCreated=len(to_insert),
            totalSkipped=len(skipped),
            skippedRecords=skipped,
        )

    async def bulk_upload_workers(self, file: UploadFile) -> dict[str, Any]:
        # 1. Validate file extension
        if not file.filename.endswith(('.xlsx', '.xls')):
            raise HTTPException(status_code=400, detail="Only Excel files (.xlsx, .xls) are allowed.")

        # 2. Read Excel into Pandas DataFrame
        try:
            contents = await file.read()
            df = pd.read_excel(io.BytesIO(contents), dtype=str) # Read everything as strings
        except Exception:
            raise HTTPException(status_code=400, detail="Unable to parse the Excel file. It may be corrupted.")

        # Strip whitespace and handle NaNs
        df = df.fillna("")
        df = df.map(lambda x: x.strip() if isinstance(x, str) else x)

        expected_columns = {"Name", "CNIC", "Department"}
        if not expected_columns.issubset(df.columns):
            raise HTTPException(
                status_code=400, 
                detail=f"Missing required columns. Expected: {', '.join(expected_columns)}"
            )

        # 3. Bulk Pre-fetch to avoid N+1 queries
        all_departments = await department_repository.get_all_departments()
        # Map lowercased department names to their ObjectIds for fuzzy matching
        dept_map = {d.name.lower(): d.id for d in all_departments}

        # Fetch all existing CNICs
        existing_workers = await worker_repository.get_all_workers()
        existing_cnics = {w.cnic for w in existing_workers if w.cnic}

        # 4. In-Memory Validation Loop
        errors: list[dict[str, Any]] = []
        valid_workers: list[Worker] = []
        seen_cnics_in_file = set()

        # iterrows() index starts at 0, Excel data rows usually start at row 2 (after headers)
        for index, row in df.iterrows():
            row_num = index + 2  
            name = row.get("Name", "")
            cnic = row.get("CNIC", "")
            dept_name = row.get("Department", "")

            # Required fields
            if not name:
                errors.append({"row": row_num, "error": "Name is missing."})
                continue
            if not cnic:
                errors.append({"row": row_num, "error": "CNIC is missing."})
                continue
            if not dept_name:
                errors.append({"row": row_num, "error": "Department is missing."})
                continue

            # CNIC validation (Basic length check example)
            if len(cnic) < 13:
                errors.append({"row": row_num, "error": f"Invalid CNIC format: {cnic}"})
                continue

            # Check Duplicates in DB
            if cnic in existing_cnics:
                errors.append({"row": row_num, "error": f"CNIC {cnic} already exists in the system."})
                continue

            # Check Duplicates in the Excel file itself
            if cnic in seen_cnics_in_file:
                errors.append({"row": row_num, "error": f"Duplicate CNIC {cnic} found within the Excel file."})
                continue
            seen_cnics_in_file.add(cnic)

            # Department Mapping
            dept_id = dept_map.get(dept_name.lower())
            if not dept_id:
                errors.append({"row": row_num, "error": f"Department '{dept_name}' does not exist in the system."})
                continue

            valid_workers.append(Worker(
                name=name,
                cnic=cnic,
                department_id=dept_id,
                status=WorkerStatus.ACTIVE
            ))

        # 5. Commit or Reject
        if errors:
            # Raise 400 and pass the structured errors back to the frontend
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"message": "Validation failed.", "errors": errors}
            )

        # If we reach here, 100% of the rows are perfectly valid
        if valid_workers:
            await Worker.insert_many(valid_workers)

        return {
            "message": f"Successfully imported {len(valid_workers)} workers.",
            "imported_count": len(valid_workers)
        }

    async def get_workers(
        self,
        status_filter: WorkerStatus | None = None,
        department_id: str | None = None,
        police_verification: PoliceVerificationStatus | None = None,
        search: str | None = None,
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

        dept_map: dict[str, str] = {}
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
                    department_name=dept_map.get(str(item.department_id)),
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

        if payload.cnic and payload.cnic != worker.cnic:
            existing_cnic = await worker_repository.get_worker_by_cnic(payload.cnic)
            if existing_cnic and str(existing_cnic.id) != str(worker.id):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Worker with CNIC '{payload.cnic}' already exists.",
                )
            worker.cnic = payload.cnic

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

    async def delete_worker(self, worker_id: str) -> dict[str, str]:
        worker = await self._get_worker_model(worker_id)
        await worker_repository.delete_worker(worker)
        return {"message": f"Worker '{worker.name}' deleted successfully."}


worker_service = WorkerService()