from datetime import datetime
from decimal import Decimal
from io import BytesIO
from typing import Any

from app.core.utils import _to_float
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape, letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


class PayrollPDFService:
    """Service for generating modern, high-precision payroll-related PDFs."""

    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()

    def _setup_custom_styles(self):
        """Setup custom paragraph styles for the documents."""
        self.styles.add(ParagraphStyle(
            name='DocHeader',
            parent=self.styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=16,
            leading=20,
            textColor=colors.HexColor('#0f172a'),
            alignment=TA_LEFT,
        ))

        self.styles.add(ParagraphStyle(
            name='DocSubHeader',
            parent=self.styles['Normal'],
            fontName='Helvetica',
            fontSize=10,
            leading=14,
            textColor=colors.HexColor('#64748b'),
            alignment=TA_LEFT,
        ))

        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=10,
            leading=13,
            textColor=colors.HexColor('#1e293b'),
            spaceAfter=4,
        ))

        self.styles.add(ParagraphStyle(
            name='ReportTitle',
            parent=self.styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=15,
            leading=18,
            textColor=colors.HexColor('#0f172a'),
            alignment=TA_CENTER,
        ))

        self.styles.add(ParagraphStyle(
            name='ReportSubtitle',
            parent=self.styles['Normal'],
            fontName='Helvetica',
            fontSize=9,
            leading=12,
            textColor=colors.HexColor('#64748b'),
            alignment=TA_CENTER,
        ))

        self.styles.add(ParagraphStyle(
            name='FooterNote',
            parent=self.styles['Normal'],
            fontName='Helvetica',
            fontSize=8,
            leading=10,
            textColor=colors.HexColor('#94a3b8'),
        ))

        # Table Header Typography
        self.styles.add(ParagraphStyle(
            name='TableHeaderLeft',
            parent=self.styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=8,
            leading=10,
            textColor=colors.white,
            alignment=TA_LEFT,
        ))

        self.styles.add(ParagraphStyle(
            name='TableHeaderRight',
            parent=self.styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=8,
            leading=10,
            textColor=colors.white,
            alignment=TA_RIGHT,
        ))

    def generate_worker_payroll_pdf(
        self,
        worker_name: str,
        cnic: str,
        department: str,
        payroll_month: int,
        payroll_year: int,
        working_days: Decimal | float,
        sunday_days: Decimal | float,
        total_days: Decimal | float,
        production_quantity: Decimal | float,
        production_amount: Decimal | float,
        other_earnings: Decimal | float,
        allowance_amount: Decimal | float,
        minimum_wage_adjustment: Decimal | float,
        gross_amount: Decimal | float,
        advance_amount: Decimal | float,
        eobi_amount: Decimal | float,
        other_deductions: Decimal | float,
        deduction_amount: Decimal | float,
        net_amount: Decimal | float,
        worker_code: str | None = None,
        company_name: str = "Askari Footwear Manufacturing",
        currency_code: str = "PKR",
        currency_symbol: str = "Rs.",
    ) -> BytesIO:
        """Generate a clean, professional payslip using CNIC as the primary identifier."""
        f_working_days = _to_float(working_days)
        f_sunday_days = _to_float(sunday_days)
        f_total_days = _to_float(total_days)
        f_prod_qty = _to_float(production_quantity)
        f_prod_amt = _to_float(production_amount)
        f_other_earn = _to_float(other_earnings)
        f_allowance = _to_float(allowance_amount)
        f_min_wage = _to_float(minimum_wage_adjustment)
        f_gross = _to_float(gross_amount)
        f_advance = _to_float(advance_amount)
        f_eobi = _to_float(eobi_amount)
        f_other_ded = _to_float(other_deductions)
        f_deductions = _to_float(deduction_amount)
        f_net = _to_float(net_amount)

        worker_cnic = cnic or worker_code or "-"

        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            leftMargin=0.5 * inch,
            rightMargin=0.5 * inch,
            topMargin=0.5 * inch,
            bottomMargin=0.5 * inch,
        )
        elements = []

        # 1. Header Banner
        month_name = datetime(payroll_year, payroll_month, 1).strftime("%B %Y")
        header_table = Table(
            [
                [
                    Paragraph(f"<b>{company_name.upper()}</b>", self.styles['DocHeader']),
                    Paragraph(f"Period: <b>{month_name}</b>", self.styles['DocSubHeader']),
                ],
                [
                    Paragraph("WORKER PIECE-RATE PAYROLL STATEMENT & SALARY SLIP", self.styles['DocSubHeader']),
                    Paragraph(f"Generated: {datetime.now().strftime('%d-%b-%Y %H:%M')}", self.styles['FooterNote']),
                ],
            ],
            colWidths=[4.5 * inch, 2.5 * inch],
        )
        header_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ]))
        elements.append(header_table)
        elements.append(Spacer(1, 0.1 * inch))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#0f172a"), spaceAfter=10))

        # 2. Worker Info Grid
        worker_info = [
            ["Worker Name", worker_name or "-", "CNIC", worker_cnic],
            ["Department", department or "-", "Pay Period", month_name],
        ]
        info_table = Table(worker_info, colWidths=[1.3 * inch, 2.3 * inch, 1.3 * inch, 2.1 * inch])
        info_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f8fafc')),
            ('BACKGROUND', (2, 0), (2, -1), colors.HexColor('#f8fafc')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#334155')),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTNAME', (2, 0), (2, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8.5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ]))
        elements.append(info_table)
        elements.append(Spacer(1, 0.15 * inch))

        # 3. Attendance Strip
        elements.append(Paragraph("ATTENDANCE SUMMARY", self.styles['SectionHeader']))
        attendance_data = [
            ["Working Days", "Sunday / Gazetted Days", "Total Registered Days"],
            [f"{f_working_days:.1f}", f"{f_sunday_days:.1f}", f"{f_total_days:.1f}"],
        ]
        att_table = Table(attendance_data, colWidths=[2.33 * inch, 2.33 * inch, 2.34 * inch])
        att_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e293b')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8.5),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor('#f8fafc')),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ]))
        elements.append(att_table)
        elements.append(Spacer(1, 0.15 * inch))

        # 4. Earnings & Deductions Tables
        earnings_list = [
            ["Earnings Item", f"Amount ({currency_code})"],
            [f"Production Quantity: {f_prod_qty:,.0f} pcs", ""],
            ["Production Earned", f"{currency_code} {f_prod_amt:,.2f}"],
            ["Other Earnings / Incentives", f"{currency_code} {f_other_earn:,.2f}"],
            ["Allowances", f"{currency_code} {f_allowance:,.2f}"],
            ["Minimum Wage Adjustment", f"{currency_code} {f_min_wage:,.2f}"],
            ["GROSS EARNINGS", f"{currency_code} {f_gross:,.2f}"],
        ]

        deductions_list = [
            ["Deductions Item", f"Amount ({currency_code})"],
            ["Advance Salary Adjustment", f"{currency_code} {f_advance:,.2f}"],
            ["EOBI Contribution", f"{currency_code} {f_eobi:,.2f}"],
            ["Other Deductions", f"{currency_code} {f_other_ded:,.2f}"],
            ["", ""],
            ["", ""],
            ["TOTAL DEDUCTIONS", f"{currency_code} {f_deductions:,.2f}"],
        ]

        earnings_table = Table(earnings_list, colWidths=[2.2 * inch, 1.25 * inch])
        earnings_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0f766e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#f0fdf4')),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))

        deductions_table = Table(deductions_list, colWidths=[2.2 * inch, 1.25 * inch])
        deductions_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#b91c1c')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#fef2f2')),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('TOPPADDING', (0, 0), (-1, -1), 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ]))

        columns_table = Table([[earnings_table, deductions_table]], colWidths=[3.5 * inch, 3.5 * inch])
        columns_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ('TOPPADDING', (0, 0), (-1, -1), 0),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ]))
        elements.append(columns_table)
        elements.append(Spacer(1, 0.15 * inch))

        # 5. Net Payable Box
        net_box = Table(
            [["NET TAKE-HOME PAYABLE", f"{currency_code} {f_net:,.2f}"]],
            colWidths=[4.2 * inch, 2.8 * inch],
        )
        net_box.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#0f172a')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.white),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('TOPPADDING', (0, 0), (-1, -1), 8),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ('LEFTPADDING', (0, 0), (-1, -1), 12),
            ('RIGHTPADDING', (0, 0), (-1, -1), 12),
        ]))
        elements.append(net_box)
        elements.append(Spacer(1, 0.45 * inch))

        # 6. Authorization Signatures
        sig_table = Table(
            [
                ["___________________________", "___________________________", "___________________________"],
                ["Prepared By (HR/Accounts)", "Verified & Approved By", "Worker's Signature / Thumb"],
            ],
            colWidths=[2.33 * inch, 2.33 * inch, 2.34 * inch],
        )
        sig_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 1), (-1, 1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, 1), 7.5),
            ('TEXTCOLOR', (0, 1), (-1, 1), colors.HexColor('#64748b')),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 2),
        ]))
        elements.append(sig_table)

        doc.build(elements)
        buffer.seek(0)
        return buffer

    def generate_labour_wise_report_pdf(
        self,
        payroll_month: int,
        payroll_year: int,
        report_rows: list[dict[str, Any]],
        company_name: str = "Askari Footwear Manufacturing",
        currency_code: str = "PKR",
        currency_symbol: str = "Rs.",
    ) -> BytesIO:
        """Generate a landscape A4 PDF for labour-wise summary."""
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=landscape(A4),
            leftMargin=0.4 * inch,
            rightMargin=0.4 * inch,
            topMargin=0.4 * inch,
            bottomMargin=0.4 * inch,
        )
        elements = []

        month_name = datetime(payroll_year, payroll_month, 1).strftime("%B %Y")
        title_box = Table(
            [
                [
                    Paragraph(f"<b>{company_name.upper()}</b>", self.styles['DocHeader']),
                    Paragraph(f"Period: <b>{month_name}</b>", self.styles['DocSubHeader']),
                ],
                [
                    Paragraph("LABOUR-WISE PIECE-RATE PAYROLL AUDIT & DISBURSEMENT REPORT", self.styles['DocSubHeader']),
                    Paragraph(f"Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", self.styles['FooterNote']),
                ],
                [
                    Paragraph(f"Total Active Workers Recorded: <b>{len(report_rows)}</b> | Piece-Rate Operations & Attendance Audit", self.styles['FooterNote']),
                    Paragraph(f"Currency: <b>{currency_code} ({currency_symbol})</b>", self.styles['FooterNote']),
                ],
            ],
            colWidths=[7.0 * inch, 3.8 * inch],
        )
        title_box.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ]))
        elements.append(title_box)
        elements.append(Spacer(1, 0.08 * inch))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#0f172a"), spaceAfter=8))

        table_data = [
            [
                Paragraph("CNIC", self.styles['TableHeaderLeft']),
                Paragraph("Worker Name", self.styles['TableHeaderLeft']),
                Paragraph("Department", self.styles['TableHeaderLeft']),
                Paragraph("Pieces", self.styles['TableHeaderRight']),
                Paragraph(f"Production<br/>({currency_code})", self.styles['TableHeaderRight']),
                Paragraph(f"Gross Pay<br/>({currency_code})", self.styles['TableHeaderRight']),
                Paragraph(f"Deductions<br/>({currency_code})", self.styles['TableHeaderRight']),
                Paragraph(f"Net Pay<br/>({currency_code})", self.styles['TableHeaderRight']),
            ]
        ]

        total_pieces = 0.0
        total_production = 0.0
        total_gross = 0.0
        total_deductions = 0.0
        total_net = 0.0

        for row in report_rows:
            f_qty = _to_float(row.get("productionQuantity", 0))
            f_prod = _to_float(row.get("productionAmount", 0))
            f_gross = _to_float(row.get("grossAmount", 0))
            f_ded = _to_float(row.get("deductionAmount", 0))
            f_net = _to_float(row.get("netAmount", 0))

            cnic_val = str(row.get("cnic") or row.get("workerCode") or "-")

            table_data.append([
                cnic_val,
                str(row.get("workerName", "-")),
                str(row.get("departmentName", "-")),
                f"{f_qty:,.0f}",
                f"{f_prod:,.2f}",
                f"{f_gross:,.2f}",
                f"{f_ded:,.2f}",
                f"{f_net:,.2f}",
            ])

            total_pieces += f_qty
            total_production += f_prod
            total_gross += f_gross
            total_deductions += f_ded
            total_net += f_net

        table_data.append([
            "", "GRAND TOTAL", "",
            f"{total_pieces:,.0f}",
            f"{total_production:,.2f}",
            f"{total_gross:,.2f}",
            f"{total_deductions:,.2f}",
            f"{total_net:,.2f}",
        ])

        col_widths = [
            1.25 * inch, 2.05 * inch, 1.8 * inch, 0.9 * inch,
            1.2 * inch, 1.2 * inch, 1.1 * inch, 1.39 * inch
        ]
        table = Table(table_data, colWidths=col_widths, repeatRows=1)

        style_rules = [
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0f172a')),
            ('VALIGN', (0, 0), (-1, 0), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 5),
            ('TOPPADDING', (0, 0), (-1, 0), 5),

            ('ALIGN', (0, 1), (2, -2), 'LEFT'),
            ('ALIGN', (3, 1), (-1, -2), 'RIGHT'),
            ('FONTSIZE', (0, 1), (-1, -2), 7.5),
            ('BOTTOMPADDING', (0, 1), (-1, -2), 3),
            ('TOPPADDING', (0, 1), (-1, -2), 3),

            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#e2e8f0')),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, -1), (-1, -1), 8),
            ('ALIGN', (0, -1), (2, -1), 'LEFT'),
            ('ALIGN', (3, -1), (-1, -1), 'RIGHT'),
            ('BOTTOMPADDING', (0, -1), (-1, -1), 5),
            ('TOPPADDING', (0, -1), (-1, -1), 5),

            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]

        for r_idx in range(1, len(report_rows) + 1):
            if r_idx % 2 == 0:
                style_rules.append(('BACKGROUND', (0, r_idx), (-1, r_idx), colors.HexColor('#f8fafc')))

        table.setStyle(TableStyle(style_rules))
        elements.append(table)

        doc.build(elements)
        buffer.seek(0)
        return buffer

    def generate_department_wise_report_pdf(
        self,
        payroll_month: int,
        payroll_year: int,
        report_rows: list[dict[str, Any]],
        company_name: str = "Askari Footwear Manufacturing",
        currency_code: str = "PKR",
        currency_symbol: str = "Rs.",
    ) -> BytesIO:
        """
        Generate an executive summary PDF grouped by department in landscape A4.
        Uses generous column widths and Paragraph headers to prevent text congestion.
        """
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=landscape(A4),
            leftMargin=0.4 * inch,
            rightMargin=0.4 * inch,
            topMargin=0.4 * inch,
            bottomMargin=0.4 * inch,
        )
        elements = []

        # 1. Header Banner (Landscape 10.89 inches printable area)
        month_name = datetime(payroll_year, payroll_month, 1).strftime("%B %Y")
        title_box = Table(
            [
                [
                    Paragraph(f"<b>{company_name.upper()}</b>", self.styles['DocHeader']),
                    Paragraph(f"Period: <b>{month_name}</b>", self.styles['DocSubHeader']),
                ],
                [
                    Paragraph("DEPARTMENT PRODUCTION & LABOUR COST DISTRIBUTION REPORT", self.styles['DocSubHeader']),
                    Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}", self.styles['FooterNote']),
                ],
                [
                    Paragraph("Cost Centre & Departmental Piece-Rate Wage Distribution Summary", self.styles['FooterNote']),
                    Paragraph(f"Currency: <b>{currency_code} ({currency_symbol})</b>", self.styles['FooterNote']),
                ],
            ],
            colWidths=[7.0 * inch, 3.89 * inch],
        )
        title_box.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
        ]))
        elements.append(title_box)
        elements.append(Spacer(1, 0.08 * inch))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#0f172a"), spaceAfter=10))

        # 2. Table Headers wrapped in Paragraphs with linebreaks to eliminate congestion
        table_data = [
            [
                Paragraph("Department Name", self.styles['TableHeaderLeft']),
                Paragraph("Active<br/>Workers", self.styles['TableHeaderRight']),
                Paragraph("Total Pieces<br/>Produced", self.styles['TableHeaderRight']),
                Paragraph(f"Gross Amount<br/>({currency_code})", self.styles['TableHeaderRight']),
                Paragraph(f"Net Payable<br/>({currency_code})", self.styles['TableHeaderRight']),
                Paragraph(f"Avg Output / Worker<br/>({currency_code})", self.styles['TableHeaderRight']),
            ]
        ]

        total_workers = 0
        total_pieces = 0.0
        total_amount = 0.0
        total_net = 0.0

        for row in report_rows:
            workers = int(_to_float(row.get("totalWorkers", 0)))
            pieces = _to_float(row.get("totalProduction", 0))
            amount = _to_float(row.get("totalAmount", 0))
            net = _to_float(row.get("totalNetAmount", 0))
            avg_val = amount / workers if workers > 0 else 0.0

            table_data.append([
                str(row.get("departmentName", "-")),
                f"{workers:,}",
                f"{pieces:,.0f}",
                f"{currency_code} {amount:,.2f}",
                f"{currency_code} {net:,.2f}",
                f"{currency_code} {avg_val:,.2f}",
            ])

            total_workers += workers
            total_pieces += pieces
            total_amount += amount
            total_net += net

        avg_total = total_amount / total_workers if total_workers > 0 else 0.0
        table_data.append([
            "TOTAL SUMMARY",
            f"{total_workers:,}",
            f"{total_pieces:,.0f}",
            f"{currency_code} {total_amount:,.2f}",
            f"{currency_code} {total_net:,.2f}",
            f"{currency_code} {avg_total:,.2f}",
        ])

        # Balanced 10.89-inch printable landscape width
        col_widths = [2.69 * inch, 1.2 * inch, 1.5 * inch, 1.8 * inch, 1.8 * inch, 1.9 * inch]
        table = Table(table_data, colWidths=col_widths, repeatRows=1)

        style_rules = [
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0f172a')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
            ('TOPPADDING', (0, 0), (-1, 0), 6),

            ('ALIGN', (0, 1), (0, -2), 'LEFT'),
            ('ALIGN', (1, 1), (-1, -2), 'RIGHT'),
            ('FONTSIZE', (0, 1), (-1, -2), 8),
            ('BOTTOMPADDING', (0, 1), (-1, -2), 4),
            ('TOPPADDING', (0, 1), (-1, -2), 4),

            # Totals summary row styling
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#e2e8f0')),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, -1), (-1, -1), 8.5),
            ('ALIGN', (0, -1), (0, -1), 'LEFT'),
            ('ALIGN', (1, -1), (-1, -1), 'RIGHT'),
            ('BOTTOMPADDING', (0, -1), (-1, -1), 6),
            ('TOPPADDING', (0, -1), (-1, -1), 6),

            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
        ]

        for r_idx in range(1, len(report_rows) + 1):
            if r_idx % 2 == 0:
                style_rules.append(('BACKGROUND', (0, r_idx), (-1, r_idx), colors.HexColor('#f8fafc')))

        table.setStyle(TableStyle(style_rules))
        elements.append(table)

        doc.build(elements)
        buffer.seek(0)
        return buffer


payroll_pdf_service = PayrollPDFService()