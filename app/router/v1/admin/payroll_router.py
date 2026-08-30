from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from beanie import PydanticObjectId

from app.schemas.v1.payroll import (
    PayrollQueryParams,
    PayrollSummaryResponse,
    MonthlyPayrollListResponse,
    PayrollAdjustmentRequest,
    PayrollStatusUpdateRequest,
    PayrollItemResponse,
)
from app.schemas.index import PayrollStatus, UserRole
from app.services.v1.payroll_service import payroll_service
from app.core.security import get_current_admin_user

router = APIRouter(prefix="/payroll", tags=["Admin - Payroll"])


@router.get(
    "",
    response_model=MonthlyPayrollListResponse,
    summary="List monthly payroll records",
    dependencies=[Depends(get_current_admin_user)],
)
async def get_payrolls(
    month: Optional[str] = Query(None, description="Month in YYYY-MM format"),
    status_filter: Optional[PayrollStatus] = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
):
    params = PayrollQueryParams(
        month=month,
        status=status_filter,
        page=page,
        limit=limit,
    )
    return await payroll_service.get_monthly_payrolls(params)


@router.get(
    "/{month}",
    response_model=PayrollSummaryResponse,
    summary="Get detailed payroll summary for a specific month (YYYY-MM)",
    dependencies=[Depends(get_current_admin_user)],
)
async def get_payroll_by_month(month: str):
    return await payroll_service.get_payroll_by_month(month_str=month)


@router.post(
    "/reconcile",
    response_model=PayrollSummaryResponse,
    summary="Generate or reconcile payroll for a given month",
    dependencies=[Depends(get_current_admin_user)],
)
async def reconcile_payroll(
    month: str = Query(..., description="Month in YYYY-MM format"),
):
    parts = month.split("-")
    year = int(parts[0])
    month_int = int(parts[1])
    payroll = await payroll_service.generate_monthly_payroll(year=year, month=month_int)
    return await payroll_service._to_payroll_summary_response(payroll, include_items=True)


@router.put(
    "/adjustments",
    response_model=PayrollItemResponse,
    summary="Update worker allowances, advance deductions, EOBI, or other deductions",
    dependencies=[Depends(get_current_admin_user)],
)
async def update_payroll_adjustment(payload: PayrollAdjustmentRequest):
    return await payroll_service.update_payroll_adjustment(payload)


@router.patch(
    "/status",
    response_model=PayrollSummaryResponse,
    summary="Update overall status of a monthly payroll record",
    dependencies=[Depends(get_current_admin_user)],
)
async def update_payroll_status(payload: PayrollStatusUpdateRequest):
    return await payroll_service.update_payroll_status(payload)
