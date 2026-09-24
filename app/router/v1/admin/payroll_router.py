import calendar
from datetime import datetime, timezone
from typing import Annotated

from app.api.response import create_response
from app.core.security import CurrentAdminUser
from app.repository.v1.department_repository import department_repository
from app.repository.v1.payroll_repository import payroll_repository
from app.repository.v1.worker_repository import worker_repository
from app.schemas.index import PayrollStatus
from app.schemas.response import BaseResponse
from app.schemas.v1.payroll import (
    DepartmentWiseReportResponse,
    LabourWiseReportResponse,
    MonthlyPayrollListResponse,
    PayrollAdjustmentRequest,
    PayrollItemResponse,
    PayrollQueryParams,
    PayrollStatusUpdateRequest,
    PayrollSummaryResponse,
)
from app.services.v1.admin.payroll_pdf_service import payroll_pdf_service
from app.services.v1.admin.payroll_service import payroll_service
from app.services.v1.admin.settings_service import settings_service
from fastapi import APIRouter, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse

router = APIRouter(prefix="/payroll", tags=["Admin - Payroll"]) 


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
    return create_response(
        data=result, message="Payrolls retrieved successfully", request=request
    ) 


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
    return create_response(
        data=result, message="Payroll summary retrieved successfully", request=request
    ) 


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
    try:
        parts = month.strip().split("-")
        if len(parts) != 2:
            raise ValueError()
        year = int(parts[0])
        month_int = int(parts[1])
        if not (1900 <= year <= 2100 and 1 <= month_int <= 12):
            raise ValueError()
    except (ValueError, IndexError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid month parameter format '{month}'. Month parameter must be in YYYY-MM format (e.g. 2026-09).",
        )

    payroll = await payroll_service.generate_monthly_payroll(
        year=year, month=month_int, generated_by_user_id=current_user.id
    )
    result = await payroll_service._to_payroll_summary_response(
        payroll, include_items=True
    ) 
    return create_response(
        data=result, message="Payroll reconciled successfully", request=request
    ) 


@router.patch(
    "/adjustments",
    response_model=BaseResponse[PayrollItemResponse],
    status_code=status.HTTP_200_OK,
    summary="Adjust worker allowances, deductions, and attendance",
) 
@router.put(
    "/adjustments",
    response_model=BaseResponse[PayrollItemResponse],
    status_code=status.HTTP_200_OK,
    summary="Adjust worker allowances, deductions, and attendance",
) 
async def update_payroll_adjustment(
    request: Request,
    payload: PayrollAdjustmentRequest,
    current_user: CurrentAdminUser,
) -> BaseResponse[PayrollItemResponse]:
    result = await payroll_service.update_payroll_adjustment(
        payload, updated_by=current_user.id
    ) 
    return create_response(
        data=result, message="Payroll adjustment updated successfully", request=request
    ) 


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
    return create_response(
        data=result, message="Payroll status updated successfully", request=request
    ) 


@router.get(
    "/items/{item_id}",
    response_model=BaseResponse[PayrollItemResponse],
    status_code=status.HTTP_200_OK,
    summary="Get a single payroll item by public ID",
)
async def get_payroll_item(
    request: Request,
    item_id: str,
    current_user: CurrentAdminUser,
) -> BaseResponse[PayrollItemResponse]:
    result = await payroll_service.get_payroll_item(item_id) 
    return create_response(
        data=result, message="Payroll item retrieved successfully", request=request
    ) 


@router.get(
    "/reports/labour-wise",
    response_model=BaseResponse[LabourWiseReportResponse],
    status_code=status.HTTP_200_OK,
    summary="Get labour-wise report data for a month",
)
async def get_labour_wise_report(
    request: Request,
    current_user: CurrentAdminUser,
    month: str = Query(..., description="Month in YYYY-MM format"), 
) -> BaseResponse[LabourWiseReportResponse]:
    parts = month.split("-") 
    year = int(parts[0]) 
    month_int = int(parts[1]) 
    result = await payroll_service.get_labour_wise_report(year=year, month=month_int)
    return create_response(
        data=result,
        message="Labour-wise report retrieved successfully",
        request=request,
    ) 


@router.get(
    "/reports/department-wise",
    response_model=BaseResponse[DepartmentWiseReportResponse],
    status_code=status.HTTP_200_OK,
    summary="Get department-wise report data for a month",
)
async def get_department_wise_report(
    request: Request,
    current_user: CurrentAdminUser,
    month: str = Query(..., description="Month in YYYY-MM format"), 
) -> BaseResponse[DepartmentWiseReportResponse]:
    parts = month.split("-") 
    year = int(parts[0]) 
    month_int = int(parts[1]) 
    result = await payroll_service.get_department_wise_report(year=year, month=month_int)
    return create_response(
        data=result,
        message="Department-wise report retrieved successfully",
        request=request,
    ) 


@router.get(
    "/pdf/{payroll_item_id}",
    status_code=status.HTTP_200_OK,
    summary="Generate PDF for a worker's payroll",
) 
async def get_payroll_pdf(
    payroll_item_id: str,
    current_user: CurrentAdminUser,
):
    item = await payroll_repository.get_payroll_item_by_identifier(payroll_item_id) 
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Payroll item not found"
        ) 

    payroll = await payroll_repository.get_payroll_by_id(item.payroll_id) 
    if not payroll:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated payroll record not found",
        ) 

    worker = await worker_repository.get_worker_by_id(item.worker_id) 
    dept = await department_repository.get_department_by_id(item.department_id) 

    _, last_day = calendar.monthrange(payroll.payroll_year, payroll.payroll_month) 
    start_dt = datetime(
        payroll.payroll_year, payroll.payroll_month, 1, 0, 0, 0, tzinfo=timezone.utc
    ) 
    end_dt = datetime(
        payroll.payroll_year,
        payroll.payroll_month,
        last_day,
        23,
        59,
        59,
        999999,
        tzinfo=timezone.utc,
    ) 

    prod_qty = await payroll_service.get_worker_production_quantity(
        worker_id=item.worker_id,
        start_date=start_dt,
        end_date=end_dt,
    ) 

    settings = await settings_service.get_system_settings() 

    pdf_buffer = payroll_pdf_service.generate_worker_payroll_pdf(
        worker_name=worker.name if worker else "Unknown",
        worker_code=worker.cnic if worker else "W-000",
        cnic=worker.cnic if worker else "-",
        department=dept.name if dept else "-",
        payroll_month=payroll.payroll_month,
        payroll_year=payroll.payroll_year,
        working_days=float(item.working_days),
        sunday_days=float(item.sunday_days),
        total_days=float(item.total_days),
        production_quantity=float(prod_qty),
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
        company_name=settings.company_name,
        currency_code=settings.currency_code,
        currency_symbol=settings.currency_symbol,
    ) 

    worker_code = worker.cnic if (worker and worker.cnic) else "worker" 
    filename = (
        f"payroll_{worker_code}_{payroll.payroll_year}_{payroll.payroll_month:02d}.pdf"
    ) 

    return StreamingResponse(
        iter([pdf_buffer.getvalue()]),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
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

    report = await payroll_service.get_labour_wise_report(year=year, month=month_int)
    # Convert typed models to dicts for ReportLab consumption
    rows = [item.model_dump(by_alias=True) for item in report.items]
    settings = await settings_service.get_system_settings() 

    pdf_buffer = payroll_pdf_service.generate_labour_wise_report_pdf(
        payroll_month=month_int,
        payroll_year=year,
        report_rows=rows,
        company_name=settings.company_name,
        currency_code=settings.currency_code,
        currency_symbol=settings.currency_symbol,
    ) 

    return StreamingResponse(
        iter([pdf_buffer.getvalue()]),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=labour_wise_report_{month}.pdf"
        },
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

    report = await payroll_service.get_department_wise_report(year=year, month=month_int)
    # Convert typed models to dicts for ReportLab consumption
    rows = [item.model_dump(by_alias=True) for item in report.items]
    settings = await settings_service.get_system_settings() 

    pdf_buffer = payroll_pdf_service.generate_department_wise_report_pdf(
        payroll_month=month_int,
        payroll_year=year,
        report_rows=rows,
        company_name=settings.company_name,
        currency_code=settings.currency_code,
        currency_symbol=settings.currency_symbol,
    ) 

    return StreamingResponse(
        iter([pdf_buffer.getvalue()]),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=department_wise_report_{month}.pdf"
        },
    ) 