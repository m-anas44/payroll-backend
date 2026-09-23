from fastapi import APIRouter, Request, status

from app.api.response import create_response
from app.core.security import CurrentOperatorUser
from app.models.department import Department
from app.repository.v1.department_repository import department_repository
from app.schemas.index import Status
from app.schemas.response import BaseResponse
from app.schemas.v1.department import DepartmentListResponse, DepartmentResponse

router = APIRouter(prefix="/departments")


@router.get(
    "",
    response_model=BaseResponse[DepartmentListResponse],
    status_code=status.HTTP_200_OK,
    summary="Get departments assigned to the authenticated operator",
)
async def get_operator_departments(
    request: Request,
    current_user: CurrentOperatorUser,
) -> BaseResponse[DepartmentListResponse]:
    user_dept_ids = current_user.department_ids or []
    print("user dept ids: ", user_dept_ids)
    if not user_dept_ids:
        empty_data = DepartmentListResponse(total=0, page=1, limit=100, items=[])
        return create_response(data=empty_data, message="No departments assigned", request=request)

    # Resolve directly from database by operator's assigned ObjectIds
    departments = await department_repository.get_departments_by_ids(user_dept_ids)
    print("department we got: ", departments)
    active_depts = [d for d in departments if d.status == Status.ACTIVE]

    response_items = [
        DepartmentResponse(
            department_public_id=dept.department_public_id,
            name=dept.name,
            code=dept.code,
            description=dept.description,
            status=dept.status,
            created_at=dept.created_at,
            updated_at=dept.updated_at,
        )
        for dept in active_depts
    ]

    result = DepartmentListResponse(
        total=len(response_items),
        page=1,
        limit=100,
        items=response_items,
    )
    return create_response(data=result, message="Departments retrieved successfully", request=request)