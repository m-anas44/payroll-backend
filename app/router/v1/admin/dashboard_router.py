from fastapi import APIRouter, Query, Request, status

from app.api.response import create_response
from app.core.security import CurrentAdminUser
from app.schemas.response import BaseResponse
from app.schemas.v1.dashboard import DashboardResponse
from app.services.v1.admin.dashboard_service import dashboard_service

router = APIRouter(prefix="/dashboard")


@router.get(
    "",
    response_model=BaseResponse[DashboardResponse],
    status_code=status.HTTP_200_OK,
    summary="Get aggregated executive dashboard metrics, visual chart data, and targets",
)
async def get_dashboard(
    request: Request,
    current_user: CurrentAdminUser,
    month: str | None = Query(
        None,
        description="Month in YYYY-MM format (defaults to active current month)",
    ),
) -> BaseResponse[DashboardResponse]:
    result = await dashboard_service.get_dashboard_data(month_str=month)
    return create_response(
        data=result,
        message="Dashboard metrics retrieved successfully",
        request=request,
    )