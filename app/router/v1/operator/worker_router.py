from fastapi import APIRouter, HTTPException, Query, Request, status

from app.api.response import create_response
from app.core.security import CurrentOperatorUser
from app.repository.v1.department_repository import department_repository
from app.schemas.index import WorkerStatus
from app.schemas.response import BaseResponse
from app.schemas.v1.worker import WorkerListResponse
from app.services.v1.admin.worker_service import worker_service

router = APIRouter(prefix="/workers")


@router.get(
    "",
    response_model=BaseResponse[WorkerListResponse],
    status_code=status.HTTP_200_OK,
    summary="Get active workers strictly scoped to the operator's authorized departments",
)
async def get_operator_workers(
    request: Request,
    current_user: CurrentOperatorUser,
    department_public_id: str | None = Query(None, alias="departmentPublicId"),
    department_id: str | None = Query(None, alias="departmentId"),
    search: str | None = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(100, ge=1, le=200),
) -> BaseResponse[WorkerListResponse]:
    user_dept_oids = current_user.department_ids or []
    if not user_dept_oids:
        empty_data = WorkerListResponse(total=0, page=page, limit=limit, items=[])
        return create_response(data=empty_data, message="No departments assigned", request=request)

    assigned_departments = await department_repository.get_departments_by_ids(user_dept_oids)
    allowed_dept_ids = {str(d.id) for d in assigned_departments if d.id}
    allowed_dept_public_ids = {d.department_public_id for d in assigned_departments if d.department_public_id}

    target_dept = department_public_id or department_id
    resolved_dept_id: str | None = None

    # 1. If department specified, verify the operator has permission to view it
    if target_dept:
        dept = await department_repository.get_department_by_identifier(target_dept)
        if not dept or (str(dept.id) not in allowed_dept_ids and dept.department_public_id not in allowed_dept_public_ids):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to view workers from this department.",
            )
        resolved_dept_id = dept.department_public_id

    result = await worker_service.get_workers(
        status_filter=WorkerStatus.ACTIVE,
        department_public_id=resolved_dept_id,
        search=search,
        page=page,
        limit=limit,
    )

    # 2. Strict scoping: ensure out-of-scope workers never leak
    if not resolved_dept_id:
        result.items = [
            w for w in result.items
            if w.department_public_id in allowed_dept_public_ids
        ]
        result.total = len(result.items)

    return create_response(data=result, message="Workers retrieved successfully", request=request)