from datetime import datetime
from io import BytesIO
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
from typing import Dict, List, Optional

class PayrollPDFService:
    """Service for generating payroll-related PDFs."""

    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()

    def _setup_custom_styles(self):
        """Setup custom paragraph styles for the PDF."""
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=16,
            textColor=colors.HexColor('#1e293b'),
            spaceAfter=12,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        ))
        
        self.styles.add(ParagraphStyle(
            name='CustomHeading',
            parent=self.styles['Heading2'],
            fontSize=12,
            textColor=colors.HexColor('#334155'),
            spaceAfter=6,
            fontName='Helvetica-Bold'
        ))

        self.styles.add(ParagraphStyle(
            name='CustomNormal',
            parent=self.styles['Normal'],
            fontSize=9,
            textColor=colors.HexColor('#475569'),
        ))

    def generate_worker_payroll_pdf(
        self,
        worker_name: str,
        worker_code: str,
        cnic: str,
        department: str,
        payroll_month: int,
        payroll_year: int,
        working_days: float,
        sunday_days: float,
        total_days: float,
        production_quantity: float,
        production_amount: float,
        other_earnings: float,
        allowance_amount: float,
        minimum_wage_adjustment: float,
        gross_amount: float,
        advance_amount: float,
        eobi_amount: float,
        other_deductions: float,
        deduction_amount: float,
        net_amount: float,
    ) -> BytesIO:
        """Generate a PDF for a worker's payroll."""
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        elements = []

        # Title
        month_name = datetime(payroll_year, payroll_month, 1).strftime("%B %Y")
        title = Paragraph(f"Payroll Statement - {month_name}", self.styles['CustomTitle'])
        elements.append(title)
        elements.append(Spacer(1, 0.2 * inch))

        # Worker Information
        worker_info = [
            ["Worker Name:", worker_name],
            ["Worker Code:", worker_code],
            ["CNIC:", cnic],
            ["Department:", department],
        ]
        
        worker_table = Table(worker_info, colWidths=[2 * inch, 4 * inch])
        worker_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f1f5f9')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#1e293b')),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e2e8f0')),
        ]))
        elements.append(worker_table)
        elements.append(Spacer(1, 0.3 * inch))

        # Attendance and Days
        elements.append(Paragraph("Attendance & Days", self.styles['CustomHeading']))
        attendance_data = [
            ["Working Days", "Sunday Days", "Total Days"],
            [f"{working_days:.1f}", f"{sunday_days:.1f}", f"{total_days:.1f}"],
        ]
        attendance_table = Table(attendance_data, colWidths=[2 * inch, 2 * inch, 2 * inch])
        attendance_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#7c3aed')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e2e8f0')),
        ]))
        elements.append(attendance_table)
        elements.append(Spacer(1, 0.2 * inch))

        # Earnings
        elements.append(Paragraph("Production & Earnings", self.styles['CustomHeading']))
        earnings_data = [
            ["Description", "Amount"],
            ["Production Quantity", f"{production_quantity:.0f}"],
            ["Production Amount", f"PKR {production_amount:,.2f}"],
            ["Other Earnings", f"PKR {other_earnings:,.2f}"],
            ["Allowance", f"PKR {allowance_amount:,.2f}"],
            ["Minimum Wage Adjustment", f"PKR {minimum_wage_adjustment:,.2f}"],
        ]
        earnings_table = Table(earnings_data, colWidths=[3 * inch, 3 * inch])
        earnings_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#059669')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e2e8f0')),
        ]))
        elements.append(earnings_table)
        elements.append(Spacer(1, 0.1 * inch))

        # Gross Amount
        gross_data = [["GROSS AMOUNT", f"PKR {gross_amount:,.2f}"]]
        gross_table = Table(gross_data, colWidths=[3 * inch, 3 * inch])
        gross_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#10b981')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        elements.append(gross_table)
        elements.append(Spacer(1, 0.2 * inch))

        # Deductions
        elements.append(Paragraph("Deductions", self.styles['CustomHeading']))
        deductions_data = [
            ["Description", "Amount"],
            ["Advance", f"PKR {advance_amount:,.2f}"],
            ["EOBI", f"PKR {eobi_amount:,.2f}"],
            ["Other Deductions", f"PKR {other_deductions:,.2f}"],
        ]
        deductions_table = Table(deductions_data, colWidths=[3 * inch, 3 * inch])
        deductions_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#ea580c')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#e2e8f0')),
        ]))
        elements.append(deductions_table)
        elements.append(Spacer(1, 0.1 * inch))

        # Total Deductions
        ded_data = [["TOTAL DEDUCTIONS", f"PKR {deduction_amount:,.2f}"]]
        ded_table = Table(ded_data, colWidths=[3 * inch, 3 * inch])
        ded_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f97316')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ]))
        elements.append(ded_table)
        elements.append(Spacer(1, 0.2 * inch))

        # Net Amount
        net_data = [["NET PAYABLE AMOUNT", f"PKR {net_amount:,.2f}"]]
        net_table = Table(net_data, colWidths=[3 * inch, 3 * inch])
        net_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#059669')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 12),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
        ]))
        elements.append(net_table)
        elements.append(Spacer(1, 0.4 * inch))

        # Footer
        footer_text = f"Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        elements.append(Paragraph(footer_text, self.styles['CustomNormal']))

        doc.build(elements)
        buffer.seek(0)
        return buffer

    def generate_labour_wise_report_pdf(
        self,
        payroll_month: int,
        payroll_year: int,
        report_rows: List[Dict],
    ) -> BytesIO:
        """Generate a PDF for labour-wise summary report."""
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=0.5 * inch, bottomMargin=0.5 * inch)
        elements = []

        # Title
        month_name = datetime(payroll_year, payroll_month, 1).strftime("%B %Y")
        title = Paragraph(f"Labour-Wise Payroll Summary - {month_name}", self.styles['CustomTitle'])
        elements.append(title)
        elements.append(Spacer(1, 0.15 * inch))

        # Table header
        table_data = [
            ["Worker Code", "Worker Name", "Department", "Pieces", "Production", "Gross", "Deductions", "Net"]
        ]

        # Add rows
        total_production = 0.0
        total_gross = 0.0
        total_deductions = 0.0
        total_net = 0.0

        for row in report_rows:
            table_data.append([
                row.get("workerCode", "-"),
                row.get("workerName", "-"),
                row.get("departmentName", "-"),
                f"{row.get('productionQuantity', 0):.0f}",
                f"PKR {row.get('productionAmount', 0):,.0f}",
                f"PKR {row.get('grossAmount', 0):,.0f}",
                f"PKR {row.get('deductionAmount', 0):,.0f}",
                f"PKR {row.get('netAmount', 0):,.0f}",
            ])
            total_production += row.get("productionAmount", 0)
            total_gross += row.get("grossAmount", 0)
            total_deductions += row.get("deductionAmount", 0)
            total_net += row.get("netAmount", 0)

        # Add totals row
        table_data.append([
            "", "TOTAL", "",
            "", f"PKR {total_production:,.0f}",
            f"PKR {total_gross:,.0f}",
            f"PKR {total_deductions:,.0f}",
            f"PKR {total_net:,.0f}",
        ])

        # Create table
        col_widths = [0.8 * inch, 1.5 * inch, 1.2 * inch, 0.6 * inch, 1 * inch, 0.9 * inch, 1 * inch, 0.9 * inch]
        table = Table(table_data, colWidths=col_widths)

        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#7c3aed')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 8),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
            
            # Data rows
            ('ALIGN', (0, 1), (2, -2), 'LEFT'),
            ('ALIGN', (3, 1), (-1, -2), 'RIGHT'),
            ('FONTSIZE', (0, 1), (-1, -2), 8),
            ('BOTTOMPADDING', (0, 1), (-1, -2), 4),
            
            # Totals row
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#f1f5f9')),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, -1), (-1, -1), 8),
            ('ALIGN', (0, -1), (2, -1), 'RIGHT'),
            ('ALIGN', (3, -1), (-1, -1), 'RIGHT'),
            ('TOPPADDING', (0, -1), (-1, -1), 6),
            ('BOTTOMPADDING', (0, -1), (-1, -1), 6),
            
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))

        elements.append(table)
        elements.append(Spacer(1, 0.3 * inch))

        # Summary
        summary_text = f"Total Workers: {len(report_rows)}<br/>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        elements.append(Paragraph(summary_text, self.styles['CustomNormal']))

        doc.build(elements)
        buffer.seek(0)
        return buffer

    def generate_department_wise_report_pdf(
        self,
        payroll_month: int,
        payroll_year: int,
        report_rows: List[Dict],
    ) -> BytesIO:
        """Generate a PDF for department-wise summary report."""
        buffer = BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=0.5 * inch, bottomMargin=0.5 * inch)
        elements = []

        # Title
        month_name = datetime(payroll_year, payroll_month, 1).strftime("%B %Y")
        title = Paragraph(f"Department-Wise Production Summary - {month_name}", self.styles['CustomTitle'])
        elements.append(title)
        elements.append(Spacer(1, 0.15 * inch))

        # Table header
        table_data = [
            ["Department", "Workers", "Total Pieces", "Total Amount", "Avg per Worker"]
        ]

        # Add rows
        total_workers = 0
        total_pieces = 0.0
        total_amount = 0.0

        for row in report_rows:
            workers = row.get("totalWorkers", 0)
            pieces = row.get("totalProduction", 0)
            amount = row.get("totalAmount", 0)
            avg = amount / workers if workers > 0 else 0

            table_data.append([
                row.get("departmentName", "-"),
                str(workers),
                f"{pieces:,.0f}",
                f"PKR {amount:,.0f}",
                f"PKR {avg:,.0f}",
            ])
            total_workers += workers
            total_pieces += pieces
            total_amount += amount

        # Add totals row
        avg_total = total_amount / total_workers if total_workers > 0 else 0
        table_data.append([
            "TOTAL",
            str(total_workers),
            f"{total_pieces:,.0f}",
            f"PKR {total_amount:,.0f}",
            f"PKR {avg_total:,.0f}",
        ])

        # Create table
        col_widths = [2 * inch, 1 * inch, 1.5 * inch, 1.5 * inch, 1.5 * inch]
        table = Table(table_data, colWidths=col_widths)

        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#7c3aed')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
            
            # Data rows
            ('ALIGN', (0, 1), (0, -2), 'LEFT'),
            ('ALIGN', (1, 1), (-1, -2), 'RIGHT'),
            ('FONTSIZE', (0, 1), (-1, -2), 9),
            ('BOTTOMPADDING', (0, 1), (-1, -2), 6),
            
            # Totals row
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#f1f5f9')),
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('FONTSIZE', (0, -1), (-1, -1), 9),
            ('ALIGN', (0, -1), (0, -1), 'LEFT'),
            ('ALIGN', (1, -1), (-1, -1), 'RIGHT'),
            ('TOPPADDING', (0, -1), (-1, -1), 8),
            ('BOTTOMPADDING', (0, -1), (-1, -1), 8),
            
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))

        elements.append(table)
        elements.append(Spacer(1, 0.3 * inch))

        # Summary
        summary_text = f"Total Departments: {len(report_rows)}<br/>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        elements.append(Paragraph(summary_text, self.styles['CustomNormal']))

        doc.build(elements)
        buffer.seek(0)
        return buffer


# Singleton instance
payroll_pdf_service = PayrollPDFService()
