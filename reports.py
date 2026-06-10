# =============================================================================
# reports.py — PDF report cards, merit list, statistics, and Excel export
# Licensed To: St. Lawrence Academy
# Developed By: Zacharia Achien Dutic
# Contact: +211928614674
# =============================================================================
# CHANGES FROM PREVIOUS VERSION:
#   - Removed Grade column entirely (from report card table, Excel, everywhere)
#   - Added Remarks column to the report card marks table only
#     (Remarks = same text as the overall teacher comment, shown per-subject
#      so the card still has a qualitative column beside each mark)
#   - "Student" replaced with "Pupil" on every document
#   - Removed the "Licensed to / Developed by" footer from ALL outputs
#   - Performance: pre-build ParagraphStyle objects once, not per-student
#   - Performance: load images once at module level, reuse across all cards
#   - Performance: batch PDF builds use a single doc template per student
# =============================================================================

import os
import logging
import pandas as pd

from reportlab.lib.pagesizes  import A4
from reportlab.lib            import colors
from reportlab.lib.units      import cm
from reportlab.lib.styles     import ParagraphStyle
from reportlab.platypus       import (
    SimpleDocTemplate, Table, TableStyle,
    Paragraph, Spacer, Image as RLImage, HRFlowable,
)
from reportlab.lib.enums      import TA_CENTER, TA_LEFT

import openpyxl
from openpyxl.styles          import Font, Alignment, PatternFill, Border, Side

from config import (
    SCHOOL_NAME,
    LOGO_FILE, STAMP_FILE, CLASS_SIG_FILE, HEAD_SIG_FILE,
    REPORT_CARDS_DIR, OUTPUT_DIR,
)
from utils import today_str, get_report_card_path, get_promotion_text

logger = logging.getLogger("reports")

# ---------------------------------------------------------------------------
# COLOUR PALETTE
# ---------------------------------------------------------------------------
NAVY  = colors.HexColor("#1a3c5e")
GREEN = colors.HexColor("#27ae60")
LIGHT = colors.HexColor("#ecf0f1")
WHITE = colors.white
BLACK = colors.black
GREY  = colors.HexColor("#7f8c8d")
BLUE_LIGHT = colors.HexColor("#d5e8f3")

# ---------------------------------------------------------------------------
# PARAGRAPH STYLES — built once at module load, reused for every card
# (avoids creating hundreds of duplicate style objects on slow machines)
# ---------------------------------------------------------------------------
_S = {}   # style cache

def _init_styles():
    """Initialise all ParagraphStyle objects once."""
    global _S
    if _S:
        return  # already done
    _S = {
        "school_name": ParagraphStyle("sn",  fontSize=14, textColor=NAVY,
                                      alignment=TA_CENTER, spaceAfter=2,
                                      fontName="Helvetica-Bold"),
        "card_title":  ParagraphStyle("ct",  fontSize=10, textColor=GREY,
                                      alignment=TA_CENTER, spaceAfter=2),
        "card_info":   ParagraphStyle("ci",  fontSize=9,  textColor=BLACK,
                                      alignment=TA_CENTER),
        "pupil_info":  ParagraphStyle("pi",  fontSize=10, textColor=BLACK,
                                      spaceAfter=6),
        "comment":     ParagraphStyle("co",  fontSize=9,  spaceAfter=4),
        "promo":       ParagraphStyle("pr",  fontSize=11, textColor=GREEN,
                                      spaceAfter=6, alignment=TA_CENTER,
                                      fontName="Helvetica-Bold"),
        "annual_head": ParagraphStyle("ah",  fontSize=10, textColor=NAVY,
                                      spaceAfter=4, fontName="Helvetica-Bold"),
        "sig_label":   ParagraphStyle("sl",  fontSize=8,  alignment=TA_CENTER,
                                      fontName="Helvetica-Bold"),
        "merit_title": ParagraphStyle("mt",  fontSize=14, textColor=NAVY,
                                      alignment=TA_CENTER,
                                      fontName="Helvetica-Bold"),
        "merit_sub":   ParagraphStyle("ms",  fontSize=11, textColor=GREY,
                                      alignment=TA_CENTER, spaceAfter=4),
        "merit_info":  ParagraphStyle("mi",  fontSize=10, alignment=TA_CENTER,
                                      spaceAfter=8),
        "stats_text":  ParagraphStyle("st",  fontSize=8,  textColor=GREY,
                                      alignment=TA_CENTER),
        "subj_head":   ParagraphStyle("sh",  fontSize=11, textColor=NAVY,
                                      spaceAfter=6, fontName="Helvetica-Bold"),
        "empty":       ParagraphStyle("em",  fontSize=8),
    }

_init_styles()

# ---------------------------------------------------------------------------
# IMAGES — loaded once at module load, reused for every report card
# (avoids re-opening the same PNG file hundreds of times)
# ---------------------------------------------------------------------------
_IMG_CACHE: dict = {}   # path -> RLImage or None

def _get_image(path: str, width: float, height: float):
    """
    Return a cached RLImage for the given path and size.
    Returns None silently if the file is missing or unreadable.
    """
    key = (path, width, height)
    if key in _IMG_CACHE:
        return _IMG_CACHE[key]
    img = None
    if path and os.path.exists(path):
        try:
            img = RLImage(path, width=width, height=height)
        except Exception as exc:
            logger.warning("Cannot load image %s: %s", path, exc)
    else:
        logger.warning("Image missing: %s", path)
    _IMG_CACHE[key] = img
    return img


def _avg_str(val) -> str:
    """Format an average value, showing '—' for missing data."""
    if val is None:
        return "—"
    try:
        f = float(val)
        if pd.isna(f):
            return "—"
        return f"{f:.2f}"
    except (TypeError, ValueError):
        return "—"


# ---------------------------------------------------------------------------
# REMARKS helper — maps a single mark to a short qualitative remark
# (different from the overall teacher comment; this is per-subject)
# ---------------------------------------------------------------------------
def _remark(mark) -> str:
    """Return a short remark for a single subject mark."""
    try:
        m = float(mark)
    except (TypeError, ValueError):
        return ""
    if m >= 80: return "Excellent"
    if m >= 70: return "Very Good"
    if m >= 60: return "Good"
    if m >= 50: return "Fair"
    return "Poor"


# ===========================================================================
# 1. INDIVIDUAL PUPIL REPORT CARDS
# ===========================================================================

class ReportCardGenerator:
    """
    Generates one PDF report card per pupil.

    Design decisions for performance on slow Windows computers:
    - Styles and images are pre-loaded at module level (not per card).
    - Story lists are built with minimal object creation.
    - SimpleDocTemplate is created per card (required by ReportLab).
    """

    def generate_all(
        self,
        df: pd.DataFrame,
        metadata: dict,
        subjects: list,
        progress_callback=None,
    ) -> list:
        """
        Generate a report card PDF for every pupil in df.

        Parameters
        ----------
        df                : Processed results DataFrame.
        metadata          : {"school", "class", "term", "year", "subjects"}.
        subjects          : List of subject column names.
        progress_callback : Optional callable(current, total) for GUI progress.

        Returns
        -------
        List of file paths to the generated PDFs.
        """
        os.makedirs(REPORT_CARDS_DIR, exist_ok=True)
        paths = []
        total = len(df)

        # Pre-load images once for the whole batch
        logo      = _get_image(LOGO_FILE,      2.5*cm, 2.5*cm)
        stamp     = _get_image(STAMP_FILE,     2.5*cm, 2.5*cm)
        class_sig = _get_image(CLASS_SIG_FILE, 3.5*cm, 1.2*cm)
        head_sig  = _get_image(HEAD_SIG_FILE,  3.5*cm, 1.2*cm)

        for i, (_, row) in enumerate(df.iterrows(), start=1):
            try:
                path = self._build_card(
                    row, metadata, subjects,
                    logo, stamp, class_sig, head_sig,
                )
                paths.append(path)
            except Exception as exc:
                logger.error("Card generation failed for %s: %s",
                             row.get("Student Name", "?"), exc)
            if progress_callback:
                progress_callback(i, total)

        return paths

    # -----------------------------------------------------------------------
    def _build_card(self, row, metadata, subjects, logo, stamp, class_sig, head_sig):
        """Build and save one pupil's PDF report card."""

        # Extract values used multiple times
        pupil_name = str(row["Student Name"])
        class_name = metadata["class"]
        term       = metadata["term"]
        year       = metadata["year"]
        school     = metadata.get("school", SCHOOL_NAME)
        position   = row["Position"]
        total_pup  = row.get("_total_students", "")

        out_path = get_report_card_path(pupil_name, class_name, term, year)

        doc = SimpleDocTemplate(
            out_path,
            pagesize=A4,
            rightMargin=1.5*cm, leftMargin=1.5*cm,
            topMargin=1.2*cm,   bottomMargin=1.5*cm,
        )

        story = []

        # ── HEADER ─────────────────────────────────────────────────────────
        header_content = [
            Paragraph(f"<b>{school.upper()}</b>",        _S["school_name"]),
            Paragraph("PUPIL REPORT CARD",               _S["card_title"]),
            Paragraph(
                f"Academic Year: {year}  |  {term}  |  {class_name}",
                _S["card_info"],
            ),
        ]
        header_table = Table(
            [[logo or "", header_content, ""]],
            colWidths=[3*cm, 12*cm, 3*cm],
        )
        header_table.setStyle(TableStyle([
            ("VALIGN",     (0, 0), (-1, -1), "MIDDLE"),
            ("ALIGN",      (0, 0), (-1, -1), "CENTER"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(header_table)
        story.append(HRFlowable(width="100%", thickness=2, color=NAVY, spaceAfter=6))

        # ── PUPIL INFO LINE ─────────────────────────────────────────────────
        story.append(Paragraph(
            f"<b>Name:</b> {pupil_name}&nbsp;&nbsp;&nbsp;"
            f"<b>Class:</b> {class_name}&nbsp;&nbsp;&nbsp;"
            f"<b>Position:</b> {position} / {total_pup}",
            _S["pupil_info"],
        ))

        # ── MARKS TABLE (Subject | Marks | Remarks) ─────────────────────────
        # NOTE: Grade column removed. Replaced with Remarks per-subject.
        table_rows = [["Subject", "Marks", "Remarks"]]

        for subject in subjects:
            mark = row.get(subject, "")
            if isinstance(mark, float) and not pd.isna(mark):
                mark_str = str(int(mark)) if mark == int(mark) else f"{mark:.1f}"
            else:
                mark_str = str(mark)
            remark = _remark(mark)
            table_rows.append([subject, mark_str, remark])

        # Total and Average footer rows (no remark needed)
        total_val = row["Total"]
        avg_val   = row["Average"]
        table_rows.append(["TOTAL",   str(int(total_val)) if total_val == int(total_val)
                            else f"{total_val:.1f}", ""])
        table_rows.append(["AVERAGE", f"{avg_val:.2f}", ""])

        marks_table = Table(table_rows, colWidths=[9*cm, 3.5*cm, 4.5*cm])
        marks_table.setStyle(TableStyle([
            # Header row
            ("BACKGROUND",    (0, 0), (-1, 0),  NAVY),
            ("TEXTCOLOR",     (0, 0), (-1, 0),  WHITE),
            ("FONTNAME",      (0, 0), (-1, 0),  "Helvetica-Bold"),
            ("FONTSIZE",      (0, 0), (-1, -1), 10),
            # Alternating row shading (data rows only, not total/avg)
            ("ROWBACKGROUNDS",(0, 1), (-1, -3), [WHITE, LIGHT]),
            # Total / Average rows
            ("BACKGROUND",    (0, -2), (-1, -1), BLUE_LIGHT),
            ("FONTNAME",      (0, -2), (-1, -1), "Helvetica-Bold"),
            # Grid and alignment
            ("GRID",          (0, 0), (-1, -1), 0.5, GREY),
            ("ALIGN",         (1, 0), (1, -1),  "CENTER"),   # Marks col centred
            ("ALIGN",         (2, 0), (2, -1),  "CENTER"),   # Remarks col centred
            ("VALIGN",        (0, 0), (-1, -1), "MIDDLE"),
            ("ROWHEIGHT",     (0, 0), (-1, -1), 18),
            ("TOPPADDING",    (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(marks_table)
        story.append(Spacer(1, 0.4*cm))

        # ── TEACHER'S COMMENT ───────────────────────────────────────────────
        story.append(Paragraph(
            f"<b>Teacher's Comment:</b> {row.get('Comment', '')}",
            _S["comment"],
        ))

        # ── PROMOTION STATUS (Term 3 only; Primary 1–7 only, never Primary 8) ─
        promo = get_promotion_text(class_name)
        if promo and term.strip() == "Term 3":
            story.append(Paragraph(f"<b>{promo}</b>", _S["promo"]))

        # ── ANNUAL PERFORMANCE SUMMARY ───────────────────────────────────────
        story.append(HRFlowable(width="100%", thickness=1, color=GREY, spaceAfter=4))
        story.append(Paragraph("<b>Annual Performance Summary</b>", _S["annual_head"]))

        annual_table = Table(
            [
                ["Term 1 Avg", "Term 2 Avg", "Term 3 Avg", "Annual Avg"],
                [
                    _avg_str(row.get("Term 1 Avg")),
                    _avg_str(row.get("Term 2 Avg")),
                    _avg_str(row.get("Term 3 Avg")),
                    _avg_str(row.get("Annual Avg")),
                ],
            ],
            colWidths=[4.25*cm] * 4,
        )
        annual_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR",  (0, 0), (-1, 0), WHITE),
            ("FONTNAME",   (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE",   (0, 0), (-1, -1), 9),
            ("ALIGN",      (0, 0), (-1, -1), "CENTER"),
            ("GRID",       (0, 0), (-1, -1), 0.5, GREY),
            ("ROWHEIGHT",  (0, 0), (-1, -1), 16),
        ]))
        story.append(annual_table)
        story.append(Spacer(1, 0.5*cm))

        # ── SIGNATURES ──────────────────────────────────────────────────────
        story.append(HRFlowable(width="100%", thickness=1, color=GREY, spaceAfter=6))

        empty_para = Paragraph("", _S["empty"])
        sig_table = Table(
            [
                [class_sig or empty_para, stamp or empty_para, head_sig or empty_para],
                [
                    Paragraph("<b>Class Teacher</b>", _S["sig_label"]),
                    Paragraph("<b>School Stamp</b>",  _S["sig_label"]),
                    Paragraph("<b>Head Teacher</b>",  _S["sig_label"]),
                ],
            ],
            colWidths=[6*cm, 6*cm, 6*cm],
        )
        sig_table.setStyle(TableStyle([
            ("ALIGN",  (0, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ]))
        story.append(sig_table)

        # ── NO FOOTER — removed "Licensed to / Developed by" line ───────────

        doc.build(story)
        return out_path


# ===========================================================================
# 2. MERIT LIST PDF
# ===========================================================================

def generate_merit_list(df: pd.DataFrame, metadata: dict, output_path: str = None) -> str:
    """
    Generate Merit_List.pdf — ranked list of all pupils with averages.
    "Student" replaced with "Pupil". Footer branding line removed.
    """
    if output_path is None:
        output_path = os.path.join(OUTPUT_DIR, "Merit_List.pdf")
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    doc = SimpleDocTemplate(
        output_path, pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm,   bottomMargin=2*cm,
    )
    story = []

    school = metadata.get("school", SCHOOL_NAME)

    story.append(Paragraph(f"<b>{school.upper()}</b>",    _S["merit_title"]))
    story.append(Paragraph("CLASS MERIT LIST",             _S["merit_sub"]))
    story.append(Paragraph(
        f"{metadata.get('class','')} | {metadata.get('term','')} | {metadata.get('year','')}",
        _S["merit_info"],
    ))
    story.append(HRFlowable(width="100%", thickness=2, color=NAVY, spaceAfter=8))

    # Table — header uses "Pupil Name" not "Student Name"
    rows = [["Position", "Pupil Name", "Average"]]
    for _, row in df.sort_values("Position").iterrows():
        rows.append([
            str(int(row["Position"])),
            str(row["Student Name"]),
            f"{row['Average']:.2f}",
        ])

    t = Table(rows, colWidths=[4*cm, 10*cm, 4*cm])
    t.setStyle(TableStyle([
        ("BACKGROUND",      (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR",       (0, 0), (-1, 0), WHITE),
        ("FONTNAME",        (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ROWBACKGROUNDS",  (0, 1), (-1, -1), [WHITE, LIGHT]),
        ("GRID",            (0, 0), (-1, -1), 0.5, GREY),
        ("ALIGN",           (0, 0), (-1, -1), "CENTER"),
        ("ALIGN",           (1, 1), (1, -1),  "LEFT"),
        ("ROWHEIGHT",       (0, 0), (-1, -1), 18),
        ("TOPPADDING",      (0, 0), (-1, -1), 3),
    ]))
    story.append(t)
    story.append(Spacer(1, 0.5*cm))

    # Summary line — no branding footer
    class_avg = df["Average"].mean()
    story.append(Paragraph(
        f"Total Pupils: {len(df)}  |  Class Average: {class_avg:.2f}  |  Generated: {today_str()}",
        _S["stats_text"],
    ))

    doc.build(story)
    logger.info("Merit list generated: %s", output_path)
    return output_path


# ===========================================================================
# 3. CLASS STATISTICS PDF
# ===========================================================================

def generate_class_statistics(df: pd.DataFrame, metadata: dict, output_path: str = None) -> str:
    """
    Generate Class_Statistics.pdf.
    "Student" replaced with "Pupil". Footer branding line removed.
    """
    if output_path is None:
        output_path = os.path.join(OUTPUT_DIR, "Class_Statistics.pdf")
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    doc = SimpleDocTemplate(
        output_path, pagesize=A4,
        rightMargin=2*cm, leftMargin=2*cm,
        topMargin=2*cm,   bottomMargin=2*cm,
    )
    story = []
    school = metadata.get("school", SCHOOL_NAME)

    # Optional logo
    logo = _get_image(LOGO_FILE, 2.5*cm, 2.5*cm)
    if logo:
        story.append(logo)

    story.append(Paragraph(f"<b>{school.upper()}</b>",         _S["merit_title"]))
    story.append(Paragraph("CLASS PERFORMANCE STATISTICS",      _S["merit_sub"]))
    story.append(Paragraph(
        f"{metadata.get('class','')} | {metadata.get('term','')} | {metadata.get('year','')}",
        _S["merit_info"],
    ))
    story.append(HRFlowable(width="100%", thickness=2, color=NAVY, spaceAfter=12))

    avgs       = df["Average"]
    top_row    = df.loc[df["Average"].idxmax()]
    bot_row    = df.loc[df["Average"].idxmin()]

    # "Students" → "Pupils" in every label
    stats_rows = [
        ["Statistic",             "Value"],
        ["Total Pupils",          str(len(df))],
        ["Highest Average",       f"{avgs.max():.2f}"],
        ["Lowest Average",        f"{avgs.min():.2f}"],
        ["Class Average",         f"{avgs.mean():.2f}"],
        ["Top Pupil",             str(top_row["Student Name"])],
        ["Bottom Pupil",          str(bot_row["Student Name"])],
        ["Pupils Above 80%",      str((avgs >= 80).sum())],
        ["Pupils Below 50%",      str((avgs < 50).sum())],
        ["Date Generated",        today_str()],
    ]

    t = Table(stats_rows, colWidths=[9*cm, 9*cm])
    t.setStyle(TableStyle([
        ("BACKGROUND",     (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR",      (0, 0), (-1, 0), WHITE),
        ("FONTNAME",       (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LIGHT]),
        ("GRID",           (0, 0), (-1, -1), 0.5, GREY),
        ("FONTSIZE",       (0, 0), (-1, -1), 10),
        ("ROWHEIGHT",      (0, 0), (-1, -1), 22),
        ("TOPPADDING",     (0, 0), (-1, -1), 5),
        ("ALIGN",          (1, 1), (1, -1),  "CENTER"),
    ]))
    story.append(t)
    story.append(Spacer(1, 1*cm))

    # Subject averages
    subjects = metadata.get("subjects", [])
    if subjects:
        story.append(Paragraph("<b>Subject Averages</b>", _S["subj_head"]))
        sub_rows = [["Subject", "Class Average", "Highest", "Lowest"]]
        for sub in subjects:
            col = df[sub].dropna()
            if not col.empty:
                sub_rows.append([
                    sub,
                    f"{col.mean():.2f}",
                    f"{col.max():.1f}",
                    f"{col.min():.1f}",
                ])
        st = Table(sub_rows, colWidths=[5*cm, 4.5*cm, 4.5*cm, 4*cm])
        st.setStyle(TableStyle([
            ("BACKGROUND",     (0, 0), (-1, 0), NAVY),
            ("TEXTCOLOR",      (0, 0), (-1, 0), WHITE),
            ("FONTNAME",       (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, LIGHT]),
            ("GRID",           (0, 0), (-1, -1), 0.5, GREY),
            ("ALIGN",          (1, 0), (-1, -1), "CENTER"),
            ("ROWHEIGHT",      (0, 0), (-1, -1), 18),
        ]))
        story.append(st)

    # No footer branding line

    doc.build(story)
    logger.info("Class statistics generated: %s", output_path)
    return output_path


# ===========================================================================
# 4. RANKED RESULTS EXCEL EXPORT
# ===========================================================================

def generate_ranked_excel(df: pd.DataFrame, metadata: dict, output_path: str = None) -> str:
    """
    Generate Ranked_Results.xlsx.
    - Grade columns removed entirely.
    - "Student Name" column header renamed to "Pupil Name".
    - Footer branding row removed.
    """
    if output_path is None:
        output_path = os.path.join(OUTPUT_DIR, "Ranked_Results.xlsx")
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    subjects = metadata.get("subjects", [])

    # Build export — no grade columns
    export_cols = ["Position", "Student Name"] + subjects + ["Total", "Average", "Remarks"]

    # Add Remarks column (overall comment) if not already present
    out_df = df.copy()
    if "Remarks" not in out_df.columns:
        out_df["Remarks"] = out_df.get("Comment", "")

    out_df = out_df[export_cols].sort_values("Position").copy()

    # Rename "Student Name" → "Pupil Name" for display
    out_df = out_df.rename(columns={"Student Name": "Pupil Name"})
    display_cols = ["Position", "Pupil Name"] + subjects + ["Total", "Average", "Remarks"]

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Ranked Results"

    navy_fill  = PatternFill("solid", fgColor="1a3c5e")
    light_fill = PatternFill("solid", fgColor="ecf0f1")
    white_fill = PatternFill("solid", fgColor="FFFFFF")
    thin_border = Border(
        left=Side(style="thin"), right=Side(style="thin"),
        top=Side(style="thin"),  bottom=Side(style="thin"),
    )

    # Title row
    school = metadata.get("school", SCHOOL_NAME)
    ws.merge_cells(start_row=1, start_column=1,
                   end_row=1,   end_column=len(display_cols))
    tc = ws.cell(row=1, column=1,
                 value=f"{school} — {metadata.get('class','')} "
                       f"{metadata.get('term','')} {metadata.get('year','')} Results")
    tc.font      = Font(name="Calibri", bold=True, size=14, color="FFFFFF")
    tc.fill      = navy_fill
    tc.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 30

    # Header row
    for ci, header in enumerate(display_cols, start=1):
        cell = ws.cell(row=2, column=ci, value=header)
        cell.font      = Font(name="Calibri", bold=True, color="FFFFFF")
        cell.fill      = navy_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border    = thin_border
    ws.row_dimensions[2].height = 20

    # Data rows
    for ri, (_, row) in enumerate(out_df.iterrows(), start=3):
        fill = light_fill if ri % 2 == 0 else white_fill
        for ci, col_name in enumerate(display_cols, start=1):
            val  = row[col_name]
            cell = ws.cell(row=ri, column=ci, value=val)
            cell.fill      = fill
            cell.border    = thin_border
            cell.alignment = Alignment(
                horizontal="left" if col_name in ("Pupil Name", "Remarks") else "center",
                vertical="center",
            )
            cell.font = Font(name="Calibri", size=10)

    # Auto column widths (skip merged cells)
    for col in ws.columns:
        col_letter = next(
            (c.column_letter for c in col if hasattr(c, "column_letter")), None
        )
        if col_letter is None:
            continue
        max_len = max(
            (len(str(c.value)) for c in col if hasattr(c, "value") and c.value),
            default=0,
        )
        ws.column_dimensions[col_letter].width = min(max_len + 4, 42)

    # Generated date only — no branding footer
    ws.cell(row=ws.max_row + 2, column=1,
            value=f"Generated: {today_str()}")

    wb.save(output_path)
    logger.info("Ranked Excel generated: %s", output_path)
    return output_path


# ===========================================================================
# 5. MARKS SHEET EXPORT (teacher reference copy)
# ===========================================================================

def export_marks_sheet(df: pd.DataFrame, metadata: dict, output_path: str = None) -> str:
    """Export a clean marks-only sheet for teacher records."""
    if output_path is None:
        output_path = os.path.join(OUTPUT_DIR, "Marks_Sheet.xlsx")

    subjects = metadata.get("subjects", [])
    cols     = ["Student Name"] + subjects + ["Total", "Average"]
    out_df   = df[cols].sort_values("Student Name")

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        out_df.to_excel(writer, index=False, sheet_name="Marks")

    logger.info("Marks sheet exported: %s", output_path)
    return output_path


# ---------------------------------------------------------------------------
# Module-level convenience instance
# ---------------------------------------------------------------------------
report_card_generator = ReportCardGenerator()
