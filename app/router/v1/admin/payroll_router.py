from typing import Optional
from fastapi import APIRouter, Depends, Query, status, HTTPException
from fastapi.responses import StreamingResponse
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
from app.services.v1.payroll_pdf_service import payroll_pdf_service
from app.repository.v1.payroll_repository import payroll_repository
from app.repository.v1.worker_repository import worker_repository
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


@router.get(
    "/items/{item_id}",
    response_model=PayrollItemResponse,
    summary="Get a single payroll item by ID (for edit modal)",
    dependencies=[Depends(get_current_admin_user)],
)
async def get_payroll_item(item_id: str):
    return await payroll_service.get_payroll_item(PydanticObjectId(item_id))


@router.get(
    "/reports/labour-wise",
    summary="Get labour-wise report data for a month",
    dependencies=[Depends(get_current_admin_user)],
)
async def get_labour_wise_report(
    month: str = Query(..., description="Month in YYYY-MM format"),
):
    """Get labour-wise summary report data as JSON."""
    parts = month.split("-")
    year = int(parts[0])
    month_int = int(parts[1])
    rows = await payroll_service.get_labour_wise_report(year=year, month=month_int)
    return {"month": month, "year": year, "items": rows}


@router.get(
    "/reports/department-wise",
    summary="Get department-wise report data for a month",
    dependencies=[Depends(get_current_admin_user)],
)
async def get_department_wise_report(
    month: str = Query(..., description="Month in YYYY-MM format"),
):
    """Get department-wise summary report data as JSON."""
    parts = month.split("-")
    year = int(parts[0])
    month_int = int(parts[1])
    rows = await payroll_service.get_department_wise_report(year=year, month=month_int)
    return {"month": month, "year": year, "items": rows}


@router.get(
    "/pdf/{payroll_item_id}",
    summary="Generate PDF for a worker's payroll",
    dependencies=[Depends(get_current_admin_user)],
)
async def get_payroll_pdf(payroll_item_id: str):
    """Generate and download a worker's payroll PDF."""
    item = await payroll_repository.get_payroll_item_by_id(PydanticObjectId(payroll_item_id))
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payroll item not found")
    
    worker = await worker_repository.get_worker_by_id(item.worker_id)
    
    # Generate PDF
    pdf_buffer = payroll_pdf_service.generate_worker_payroll_pdf(
        worker_name=worker.name if worker else "Unknown",
        worker_code=worker.cnic if worker else "W-000",
        cnic=worker.cnic if worker else "-",
        department="-",  # TODO: Get department name
        payroll_month=1,  # TODO: Get from payroll
        payroll_year=2024,  # TODO: Get from payroll
        working_days=float(item.working_days),
        sunday_days=float(item.sunday_days),
        total_days=float(item.total_days),
        production_quantity=float(item.production_amount),  # Using as quantity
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
    summary="Generate labour-wise summary report PDF",
    dependencies=[Depends(get_current_admin_user)],
)
async def get_labour_wise_report_pdf(
    month: str = Query(..., description="Month in YYYY-MM format"),
):
    """Generate and download labour-wise summary report as PDF."""
    parts = month.split("-")
    year = int(parts[0])
    month_int = int(parts[1])
    
    rows = await payroll_service.get_labour_wise_report(year=year, month=month_int)
    
    # Generate PDF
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
    summary="Generate department-wise summary report PDF",
    dependencies=[Depends(get_current_admin_user)],
)
async def get_department_wise_report_pdf(
    month: str = Query(..., description="Month in YYYY-MM format"),
):
    """Generate and download department-wise summary report as PDF."""
    parts = month.split("-")
    year = int(parts[0])
    month_int = int(parts[1])
    
    rows = await payroll_service.get_department_wise_report(year=year, month=month_int)
    
    # Generate PDF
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
