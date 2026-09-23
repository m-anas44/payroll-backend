from decimal import Decimal
from io import BytesIO

from app.services.v1.admin.payroll_pdf_service import payroll_pdf_service


class TestPayrollPDFService:
    def test_generate_worker_payroll_pdf_returns_valid_bytesio(self):
        pdf_buffer = payroll_pdf_service.generate_worker_payroll_pdf(
            worker_name="Nayab Tariq",
            worker_code="W-1001",
            cnic="35201-1234567-1",
            department="Cutting Department",
            payroll_month=3,
            payroll_year=2026,
            working_days=26.0,
            sunday_days=4.0,
            total_days=30.0,
            production_quantity=1500.0,
            production_amount=Decimal("45000.00"),
            other_earnings=Decimal("2000.00"),
            allowance_amount=Decimal("3000.00"),
            minimum_wage_adjustment=Decimal("0.00"),
            gross_amount=Decimal("50000.00"),
            advance_amount=Decimal("5000.00"),
            eobi_amount=Decimal("500.00"),
            other_deductions=Decimal("0.00"),
            deduction_amount=Decimal("5500.00"),
            net_amount=Decimal("44500.00"),
            company_name="Askari Footwear Manufacturing",
            currency_code="PKR",
            currency_symbol="Rs.",
        )

        assert isinstance(pdf_buffer, BytesIO)
        content = pdf_buffer.getvalue()
        assert len(content) > 1000
        # Valid PDF header
        assert content.startswith(b"%PDF-")

    def test_generate_labour_wise_report_pdf_returns_valid_bytesio(self):
        rows = [
            {
                "workerCode": "W-101",
                "workerName": "Zahid Khan",
                "departmentName": "Stitching",
                "productionQuantity": 1200,
                "productionAmount": 36000.0,
                "grossAmount": 38000.0,
                "deductionAmount": 2000.0,
                "netAmount": 36000.0,
            }
        ]

        pdf_buffer = payroll_pdf_service.generate_labour_wise_report_pdf(
            payroll_month=3,
            payroll_year=2026,
            report_rows=rows,
            company_name="Askari Footwear Manufacturing",
            currency_code="PKR",
            currency_symbol="Rs.",
        )

        assert isinstance(pdf_buffer, BytesIO)
        content = pdf_buffer.getvalue()
        assert len(content) > 1000
        assert content.startswith(b"%PDF-")

    def test_generate_department_wise_report_pdf_returns_valid_bytesio(self):
        rows = [
            {
                "departmentName": "Cutting",
                "totalWorkers": 15,
                "totalProduction": 8500,
                "totalAmount": 255000.0,
                "totalNetAmount": 240000.0,
            }
        ]

        pdf_buffer = payroll_pdf_service.generate_department_wise_report_pdf(
            payroll_month=3,
            payroll_year=2026,
            report_rows=rows,
            company_name="Askari Footwear Manufacturing",
            currency_code="PKR",
            currency_symbol="Rs.",
        )

        assert isinstance(pdf_buffer, BytesIO)
        content = pdf_buffer.getvalue()
        assert len(content) > 1000
        assert content.startswith(b"%PDF-")
