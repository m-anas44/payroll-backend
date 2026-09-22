import base64
import io
from datetime import datetime, timezone, timedelta

from beanie.operators import In
from fastapi import HTTPException, status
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

from app.core.utils import format_display_id
from app.models.department import Department
from app.repository.v1.department_repository import department_repository
from app.repository.v1.worker_repository import worker_repository
from app.schemas.index import PoliceVerificationStatus, WorkerStatus
from app.schemas.v1.worker import WorkerExportPdfResponse
from app.services.v1.admin.settings_service import settings_service


class NumberedCanvas(canvas.Canvas):
    """Adds 'Page X of Y' and standardized confidential footer to all pages."""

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

        page_w, _ = landscape(A4)
        margin = 26
        footer_text = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(page_w - margin, 18, footer_text)
        self.drawString(margin, 18, "Confidential — Internal Company Document")
        self.setStrokeColor(colors.HexColor("#cbd5e1"))
        self.setLineWidth(0.5)
        self.line(margin, 28, page_w - margin, 28)
        self.restoreState()


class WorkerPDFService:

    async def export_workers_pdf(
        self,
        status_filter: WorkerStatus | None = None,
        department_public_id: str | None = None,
        police_verification: PoliceVerificationStatus | None = None,
        search: str | None = None,
    ) -> WorkerExportPdfResponse:
        # 1. Fetch system branding settings[cite: 20]
        company_settings = await settings_service.get_system_settings()
        company_name = company_settings.company_name or "Askari Garments"

        # 2. Resolve department filter if provided[cite: 20]
        dept_oid = None
        dept_filter_name = None
        if department_public_id:
            dept = await department_repository.get_department_by_public_id(department_public_id)
            if not dept:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Department '{department_public_id}' not found.",
                )
            dept_oid = dept.id
            dept_filter_name = dept.name

        # 3. Query workers[cite: 20]
        workers = await worker_repository.get_all_workers_filtered(
            status=status_filter,
            department_id=dept_oid,
            police_verification=police_verification,
            search=search,
        )

        dept_ids = list({w.department_id for w in workers if w.department_id})
        dept_map: dict[str, str] = {}
        if dept_ids:
            departments = await Department.find(In(Department.id, dept_ids)).to_list()
            dept_map = {str(d.id): d.name for d in departments}

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=landscape(A4),
            leftMargin=26,
            rightMargin=26,
            topMargin=26,
            bottomMargin=36,
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "CompanyTitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=18,
            textColor=colors.HexColor("#0f172a"),
        )
        subtitle_style = ParagraphStyle(
            "Subtitle",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9.5,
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
            fontSize=7.5,
            leading=9,
            textColor=colors.white,
        )
        td_style = ParagraphStyle(
            "TD",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=7.5,
            leading=9.5,
            textColor=colors.HexColor("#1e293b"),
        )
        td_bold = ParagraphStyle(
            "TDBold",
            parent=td_style,
            fontName="Helvetica-Bold",
        )
        td_mono = ParagraphStyle(
            "TDMono",
            parent=td_style,
            fontName="Courier",
            fontSize=7.5,
            leading=9,
        )

        story = []

        # Header Block
        meta_lines = [
            f"Generated: <b>{datetime.now(timezone(timedelta(hours=5))).strftime('%d-%b-%Y %H:%M PKT')}</b>",
            f"Total Workforce: <b>{len(workers)}</b>",
        ]
        if dept_filter_name:
            meta_lines.append(f"Department: <b>{dept_filter_name}</b>")

        header_table = Table(
            [
                [
                    Paragraph(company_name.upper(), title_style),
                    Paragraph("<br/>".join(meta_lines), meta_style),
                ],
                [
                    Paragraph("WORKERS DEMOGRAPHICS & PROFILE DIRECTORY", subtitle_style),
                    "",
                ],
            ],
            colWidths=[520, 270],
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
        story.append(Spacer(1, 6))
        story.append(
            HRFlowable(
                width="100%",
                thickness=1.2,
                color=colors.HexColor("#0f172a"),
                spaceAfter=8,
            )
        )

        # 10 Demographic Columns directly matching Worker model
        headers = [
            Paragraph("#", th_style),
            Paragraph("Full Name & Relation", th_style),
            Paragraph("CNIC Number", th_style),
            Paragraph("Department", th_style),
            Paragraph("Skill / Trade", th_style),
            Paragraph("Contact Number", th_style),
            Paragraph("Gender", th_style),
            Paragraph("Date of Birth", th_style),
            Paragraph("Joining Date", th_style),
            Paragraph("Residential Address", th_style),
        ]
        table_data = [headers]

        if workers:
            for idx, w in enumerate(workers, start=1):
                dept_name = dept_map.get(str(w.department_id), "—")

                # Name and Father/Husband Name
                name_display = f"<b>{w.name}</b>"
                if w.father_husband_name:
                    name_display += f"<br/><font color='#64748b' size='6.5'>S/O, W/O {w.father_husband_name}</font>"

                # Dates
                dob_str = w.date_of_birth.strftime("%d-%b-%Y") if w.date_of_birth else "—"
                doj_str = w.date_of_joining.strftime("%d-%b-%Y") if w.date_of_joining else "—"

                # Attributes directly from model
                gender_str = w.gender.value.title() if w.gender else "—"
                skill_str = w.skill or "General"
                contact_str = w.contact_number or "—"
                address_str = w.address or "—"

                table_data.append(
                    [
                        Paragraph(str(idx), td_mono),
                        Paragraph(name_display, td_style),
                        Paragraph(format_display_id(w.cnic), td_mono),
                        Paragraph(dept_name, td_bold),
                        Paragraph(skill_str, td_style),
                        Paragraph(contact_str, td_mono),
                        Paragraph(gender_str, td_style),
                        Paragraph(dob_str, td_style),
                        Paragraph(doj_str, td_style),
                        Paragraph(address_str, td_style),
                    ]
                )
        else:
            table_data.append(
                [Paragraph("No worker records found matching the specified parameters.", td_style)]
                + [""] * 9
            )

        # Exact 790pt printable width for A4 landscape (842 - 52 = 790)
        col_widths = [24, 126, 92, 85, 75, 80, 45, 65, 65, 133]
        worker_table = Table(table_data, colWidths=col_widths, repeatRows=1)
        worker_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
                ]
            )
        )
        story.append(worker_table)

        doc.build(story, canvasmaker=NumberedCanvas)
        pdf_bytes = buffer.getvalue()

        filename = f"workers_demographics_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}.pdf"

        return WorkerExportPdfResponse(
            filename=filename,
            contentType="application/pdf",
            fileBase64=base64.b64encode(pdf_bytes).decode("utf-8"),
        )


worker_pdf_service = WorkerPDFService()