from typing import Annotated, Any

from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse

from app.api.response import create_response
from app.core.security import get_current_admin_user
from app.models.user import User
from app.repository.v1.payroll_repository import payroll_repository
from app.repository.v1.worker_repository import worker_repository
from app.schemas.index import PayrollStatus
from app.schemas.response import BaseResponse
from app.schemas.v1.payroll import (
    MonthlyPayrollListResponse,
    PayrollAdjustmentRequest,
    PayrollItemResponse,
    PayrollQueryParams,
    PayrollStatusUpdateRequest,
    PayrollSummaryResponse,
)
from app.services.v1.payroll_pdf_service import payroll_pdf_service
from app.services.v1.payroll_service import payroll_service

router = APIRouter(prefix="/payroll", tags=["Admin - Payroll"])
CurrentAdminUser = Annotated[User, Depends(get_current_admin_user)]


@router.get(
    "",
    response_model=BaseResponse[MonthlyPayrollListResponse],
    status_code=status.HTTP_200_OK,
    summary="List monthly payroll records",
)
async def get_payrolls(
    request: Request,
    current_user: CurrentAdminUser,
    month: str | None = Query(None, description="Month in YYYY-MM format"),
    status_filter: PayrollStatus | None = Query(None, alias="status"),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
) -> BaseResponse[MonthlyPayrollListResponse]:
    params = PayrollQueryParams(
        month=month,
        status=status_filter,
        page=page,
        limit=limit,
    )
    result = await payroll_service.get_monthly_payrolls(params)
    return create_response(data=result, message="Payrolls retrieved successfully", request=request)


@router.get(
    "/{month}",
    response_model=BaseResponse[PayrollSummaryResponse],
    status_code=status.HTTP_200_OK,
    summary="Get detailed payroll summary for a specific month (YYYY-MM)",
)
async def get_payroll_by_month(
    request: Request,
    month: str,
    current_user: CurrentAdminUser,
) -> BaseResponse[PayrollSummaryResponse]:
    result = await payroll_service.get_payroll_by_month(month_str=month)
    return create_response(data=result, message="Payroll summary retrieved successfully", request=request)


@router.post(
    "/reconcile",
    response_model=BaseResponse[PayrollSummaryResponse],
    status_code=status.HTTP_200_OK,
    summary="Generate or reconcile payroll for a given month",
)
async def reconcile_payroll(
    request: Request,
    current_user: CurrentAdminUser,
    month: str = Query(..., description="Month in YYYY-MM format"),
) -> BaseResponse[PayrollSummaryResponse]:
    parts = month.split("-")
    year = int(parts[0])
    month_int = int(parts[1])
    payroll = await payroll_service.generate_monthly_payroll(year=year, month=month_int)
    result = await payroll_service._to_payroll_summary_response(payroll, include_items=True)
    return create_response(data=result, message="Payroll reconciled successfully", request=request)


@router.put(
    "/adjustments",
    response_model=BaseResponse[PayrollItemResponse],
    status_code=status.HTTP_200_OK,
    summary="Update worker allowances, advance deductions, EOBI, or other deductions",
)
async def update_payroll_adjustment(
    request: Request,
    payload: PayrollAdjustmentRequest,
    current_user: CurrentAdminUser,
) -> BaseResponse[PayrollItemResponse]:
    result = await payroll_service.update_payroll_adjustment(payload)
    return create_response(data=result, message="Payroll adjustment updated successfully", request=request)


@router.patch(
    "/status",
    response_model=BaseResponse[PayrollSummaryResponse],
    status_code=status.HTTP_200_OK,
    summary="Update overall status of a monthly payroll record",
)
async def update_payroll_status(
    request: Request,
    payload: PayrollStatusUpdateRequest,
    current_user: CurrentAdminUser,
) -> BaseResponse[PayrollSummaryResponse]:
    result = await payroll_service.update_payroll_status(payload)
    return create_response(data=result, message="Payroll status updated successfully", request=request)


@router.get(
    "/items/{item_id}",
    response_model=BaseResponse[PayrollItemResponse],
    status_code=status.HTTP_200_OK,
    summary="Get a single payroll item by ID (for edit modal)",
)
async def get_payroll_item(
    request: Request,
    item_id: str,
    current_user: CurrentAdminUser,
) -> BaseResponse[PayrollItemResponse]:
    result = await payroll_service.get_payroll_item(PydanticObjectId(item_id))
    return create_response(data=result, message="Payroll item retrieved successfully", request=request)


@router.get(
    "/reports/labour-wise",
    response_model=BaseResponse[dict[str, Any]],
    status_code=status.HTTP_200_OK,
    summary="Get labour-wise report data for a month",
)
async def get_labour_wise_report(
    request: Request,
    current_user: CurrentAdminUser,
    month: str = Query(..., description="Month in YYYY-MM format"),
) -> BaseResponse[dict[str, Any]]:
    parts = month.split("-")
    year = int(parts[0])
    month_int = int(parts[1])
    rows = await payroll_service.get_labour_wise_report(year=year, month=month_int)
    result = {"month": month, "year": year, "items": rows}
    return create_response(data=result, message="Labour-wise report retrieved successfully", request=request)


@router.get(
    "/reports/department-wise",
    response_model=BaseResponse[dict[str, Any]],
    status_code=status.HTTP_200_OK,
    summary="Get department-wise report data for a month",
)
async def get_department_wise_report(
    request: Request,
    current_user: CurrentAdminUser,
    month: str = Query(..., description="Month in YYYY-MM format"),
) -> BaseResponse[dict[str, Any]]:
    parts = month.split("-")
    year = int(parts[0])
    month_int = int(parts[1])
    rows = await payroll_service.get_department_wise_report(year=year, month=month_int)
    result = {"month": month, "year": year, "items": rows}
    return create_response(data=result, message="Department-wise report retrieved successfully", request=request)


@router.get(
    "/pdf/{payroll_item_id}",
    status_code=status.HTTP_200_OK,
    summary="Generate PDF for a worker's payroll",
)
async def get_payroll_pdf(
    payroll_item_id: str,
    current_user: CurrentAdminUser,
):
    item = await payroll_repository.get_payroll_item_by_id(PydanticObjectId(payroll_item_id))
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll item not found")

    worker = await worker_repository.get_worker_by_id(item.worker_id)

    pdf_buffer = payroll_pdf_service.generate_worker_payroll_pdf(
        worker_name=worker.name if worker else "Unknown",
        worker_code=worker.cnic if worker else "W-000",
        cnic=worker.cnic if worker else "-",
        department="-",
        payroll_month=1,
        payroll_year=2024,
        working_days=float(item.working_days),
        sunday_days=float(item.sunday_days),
        total_days=float(item.total_days),
        production_quantity=float(item.production_amount),
        production_amount=float(item.production_amount),
        other_earnings=float(item.other_earnings),
        allowance_amount=float(item.allowance_amount),
        minimum_wage_adjustment=float(item.minimum_wage_adjustment),
        gross_amount=float(item.gross_amount),
        advance_amount=float(item.advance_amount),
        eobi_amount=float(item.eobi_amount),
        other_deductions=float(item.other_deductions),
        deduction_amount=float(item.deduction_amount),
        net_amount=float(item.net_amount),
    )

    return StreamingResponse(
        iter([pdf_buffer.getvalue()]),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=payroll_{worker.cnic if worker else 'unknown'}.pdf"}
    )


@router.get(
    "/reports/labour-wise/pdf",
    status_code=status.HTTP_200_OK,
    summary="Generate labour-wise summary report PDF",
)
async def get_labour_wise_report_pdf(
    current_user: CurrentAdminUser,
    month: str = Query(..., description="Month in YYYY-MM format"),
):
    parts = month.split("-")
    year = int(parts[0])
    month_int = int(parts[1])

    rows = await payroll_service.get_labour_wise_report(year=year, month=month_int)

    pdf_buffer = payroll_pdf_service.generate_labour_wise_report_pdf(
        payroll_month=month_int,
        payroll_year=year,
        report_rows=rows,
    )

    return StreamingResponse(
        iter([pdf_buffer.getvalue()]),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=labour_wise_report_{month}.pdf"}
    )


@router.get(
    "/reports/department-wise/pdf",
    status_code=status.HTTP_200_OK,
    summary="Generate department-wise summary report PDF",
)
async def get_department_wise_report_pdf(
    current_user: CurrentAdminUser,
    month: str = Query(..., description="Month in YYYY-MM format"),
):
    parts = month.split("-")
    year = int(parts[0])
    month_int = int(parts[1])

    rows = await payroll_service.get_department_wise_report(year=year, month=month_int)

    pdf_buffer = payroll_pdf_service.generate_department_wise_report_pdf(
        payroll_month=month_int,
        payroll_year=year,
        report_rows=rows,
    )

    return StreamingResponse(
        iter([pdf_buffer.getvalue()]),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=department_wise_report_{month}.pdf"}
    )
