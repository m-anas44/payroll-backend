import base64
import io
from datetime import datetime, timezone

from app.models.department import Department
from app.repository.v1.worker_repository import worker_repository
from app.schemas.index import PoliceVerificationStatus, WorkerStatus
from app.schemas.v1.worker import WorkerExportPdfResponse

# 1. Import settings service for company details
from app.services.v1.admin.settings_service import settings_service
from beanie import PydanticObjectId
from fastapi import HTTPException, status

# 2. ReportLab imports for PDF generation
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


class NumberedCanvas(canvas.Canvas):
    """Adds 'Page X of Y' and standard footer to all pages."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_number(num_pages)
            super().showPage()
        super().save()

    def draw_page_number(self, page_count: int):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748b"))
        
        # Footer line & text
        page_w, _ = landscape(A4)
        footer_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(page_w - 36, 20, footer_text)
        self.drawString(36, 20, "Confidential — Internal Company Document")
        self.setStrokeColor(colors.HexColor("#cbd5e1"))
        self.setLineWidth(0.5)
        self.line(36, 30, page_w - 36, 30)
        self.restoreState()


class WorkerPDFService:

    async def export_workers_pdf(
        self,
        status_filter: WorkerStatus | None = None,
        department_id: str | None = None,
        police_verification: PoliceVerificationStatus | None = None,
        search: str | None = None,
    ) -> WorkerExportPdfResponse:
        # 1. Fetch system settings for company name
        company_settings = await settings_service.get_system_settings()
        company_name = company_settings.company_name or "Askari Garments"

        # 2. Parse department filter
        parsed_dept_id = None
        if department_id:
            if not PydanticObjectId.is_valid(department_id):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid department ID format.",
                )
            parsed_dept_id = PydanticObjectId(department_id)

        # 3. Retrieve filtered workers and map department names
        workers = await worker_repository.get_all_workers_filtered(
            status=status_filter,
            department_id=parsed_dept_id,
            police_verification=police_verification,
            search=search,
        )

        dept_ids = list({w.department_id for w in workers if w.department_id})
        dept_map: dict[str, str] = {}
        if dept_ids:
            departments = await Department.find({"_id": {"$in": dept_ids}}).to_list()
            dept_map = {str(d.id): d.name for d in departments}

        # 4. Build PDF document in buffer
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=landscape(A4),
            leftMargin=36,
            rightMargin=36,
            topMargin=36,
            bottomMargin=42,
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "CompanyTitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=18,
            textColor=colors.HexColor("#0f172a"),
        )
        subtitle_style = ParagraphStyle(
            "Subtitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10,
            leading=12,
            textColor=colors.HexColor("#2563eb"),
        )
        meta_style = ParagraphStyle(
            "Meta",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#475569"),
            alignment=2,
        )
        th_style = ParagraphStyle(
            "TH",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=9,
            textColor=colors.white,
        )
        td_style = ParagraphStyle(
            "TD",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=8,
            leading=10,
            textColor=colors.HexColor("#1e293b"),
        )
        td_mono = ParagraphStyle(
            "TDMono",
            parent=td_style,
            fontName="Courier",
            fontSize=8,
            leading=9,
        )

        story = []

        header_table = Table(
            [
                [
                    Paragraph(company_name.upper(), title_style),
                    Paragraph(
                        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}<br/>"
                        f"Total Records: <b>{len(workers)}</b>",
                        meta_style,
                    ),
                ],
                [
                    Paragraph("WORKERS DIRECTORY / MASTER LIST REPORT", subtitle_style),
                    "",
                ],
            ],
            colWidths=[500, 270],
        )
        header_table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                ]
            )
        )
        story.append(header_table)
        story.append(Spacer(1, 8))
        story.append(
            HRFlowable(
                width="100%",
                thickness=1,
                color=colors.HexColor("#cbd5e1"),
                spaceAfter=10,
            )
        )

        headers = [
            Paragraph("#", th_style),
            Paragraph("Full Name", th_style),
            Paragraph("CNIC", th_style),
            Paragraph("Department", th_style),
            Paragraph("Designation / Skill", th_style),
            Paragraph("Joining Date", th_style),
            Paragraph("Contact", th_style),
            Paragraph("Police Ver.", th_style),
            Paragraph("Status", th_style),
        ]
        table_data = [headers]

        if workers:
            for idx, w in enumerate(workers, start=1):
                dept_name = dept_map.get(str(w.department_id), "—")
                doj = w.date_of_joining.strftime("%d %b %Y") if w.date_of_joining else "—"
                contact = w.contact_number or "—"
                skill = w.skill or "—"
                police_ver = (
                    "Verified" if w.police_verification == PoliceVerificationStatus.YES else "Pending"
                )
                status_str = w.status.value.title() if w.status else "Active"

                table_data.append(
                    [
                        Paragraph(str(idx), td_mono),
                        Paragraph(w.name, td_style),
                        Paragraph(w.cnic, td_mono),
                        Paragraph(dept_name, td_style),
                        Paragraph(skill, td_style),
                        Paragraph(doj, td_style),
                        Paragraph(contact, td_mono),
                        Paragraph(police_ver, td_style),
                        Paragraph(status_str, td_style),
                    ]
                )
        else:
            table_data.append(
                [Paragraph("No workers found matching the specified criteria.", td_style)]
                + [""] * 8
            )

        col_widths = [26, 130, 96, 105, 110, 75, 88, 70, 70]
        worker_table = Table(table_data, colWidths=col_widths, repeatRows=1)
        worker_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
                ]
            )
        )
        story.append(worker_table)

        doc.build(story, canvasmaker=NumberedCanvas)
        pdf_bytes = buffer.getvalue()

        filename = f"workers_report_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.pdf"

        # 5. Return standardized schema payload
        return WorkerExportPdfResponse(
            filename=filename,
            contentType="application/pdf",
            fileBase64=base64.b64encode(pdf_bytes).decode("utf-8"),
        )

worker_pdf_service = WorkerPDFService()