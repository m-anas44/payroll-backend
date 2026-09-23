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
    user_dept_ids = {str(d) for d in (current_user.department_ids or [])}
    target_dept = department_public_id or department_id

    # 1. If department specified, verify the operator has permission to view it
    if target_dept:
        dept = await department_repository.get_department_by_identifier(target_dept)
        if not dept or str(dept.id) not in user_dept_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to view workers from this department.",
            )
        resolved_dept_id = dept.department_public_id
    else:
        resolved_dept_id = None

    result = await worker_service.get_workers(
        status_filter=WorkerStatus.ACTIVE,
        department_public_id=resolved_dept_id,
        search=search,
        page=page,
        limit=limit,
    )

    # 2. Safety filter: If no single department was filtered, ensure no out-of-scope workers leak
    if not resolved_dept_id and user_dept_ids:
        result.items = [
            w for w in result.items
            if str(getattr(w, "department_id", "")) in user_dept_ids or
               str(getattr(w, "department_public_id", "")) in user_dept_ids
        ]
        result.total = len(result.items)

    return create_response(data=result, message="Workers retrieved successfully", request=request)