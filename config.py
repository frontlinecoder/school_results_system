# =============================================================================
# config.py — Central configuration for School Results Management System
# Licensed To: St. Lawrence Academy
# Developed By: Zacharia Achien Dutic
# Contact: +211928614674
# =============================================================================
# PURPOSE: All tunable settings live here. Teachers or admins can change
# grading scales, comments, subjects, etc., WITHOUT touching other code.
# =============================================================================

import os

# ---------------------------------------------------------------------------
# SCHOOL BRANDING
# ---------------------------------------------------------------------------
SCHOOL_NAME = "St. Lawrence Academy"      # Printed on all reports
DEVELOPER   = "Zacharia Achien Dutic"     # Shown in About screen only
CONTACT     = "+211928614674"             # Shown in About screen only
LICENSE_TO  = "St. Lawrence Academy"      # Shown in About screen only
# NOTE: Developer/contact footer has been removed from all PDF and Excel outputs.
# These values only appear on the About / Settings screen inside the app.

# ---------------------------------------------------------------------------
# CLASSES SUPPORTED
# ---------------------------------------------------------------------------
# Add or remove classes here if the school structure changes.
CLASSES = [
    "Primary 1",
    "Primary 2",
    "Primary 3",
    "Primary 4",
    "Primary 5",
    "Primary 6",
    "Primary 7",
    "Primary 8",
]

# The highest class that receives a PROMOTION notice on the report card.
# Primary 8 graduates, so no "promoted to …" text appears for them.
MAX_PROMOTED_CLASS = "Primary 7"

# ---------------------------------------------------------------------------
# TERMS
# ---------------------------------------------------------------------------
TERMS = ["Term 1", "Term 2", "Term 3"]

# ---------------------------------------------------------------------------
# DEFAULT SUBJECTS
# ---------------------------------------------------------------------------
# Teachers can add/remove via the Subject Management screen.
# The processor always reads subjects dynamically from the stored files,
# so changing this list only affects NEW subject creation, not old data.
DEFAULT_SUBJECTS = [
    "English",
    "Mathematics",
    "Science",
    "SST",
    "CRE",
]

# ---------------------------------------------------------------------------
# GRADING SCALE
# ---------------------------------------------------------------------------
# Format: list of (minimum_score, grade_letter) tuples, highest first.
# To change grades, edit the numbers below — nowhere else.
GRADING_SCALE = [
    (80, "A"),
    (70, "B"),
    (60, "C"),
    (50, "D"),
    (0,  "F"),
]

# ---------------------------------------------------------------------------
# TEACHER COMMENTS (based on average score)
# ---------------------------------------------------------------------------
# Format: list of (minimum_average, comment_string) tuples, highest first.
COMMENTS_SCALE = [
    (85, "Excellent performance. Keep it up."),
    (75, "Very good work. Continue improving."),
    (65, "Good effort. More practice needed."),
    (50, "Fair performance. Work harder."),
    (0,  "Needs significant improvement."),
]

# ---------------------------------------------------------------------------
# MARKS RANGE
# ---------------------------------------------------------------------------
MIN_MARK = 0      # Lowest valid mark
MAX_MARK = 100    # Highest valid mark

# ---------------------------------------------------------------------------
# AUTO-SAVE INTERVAL (seconds)
# ---------------------------------------------------------------------------
AUTO_SAVE_INTERVAL = 30   # Marks entry screen saves automatically every 30 s

# ---------------------------------------------------------------------------
# FILE / FOLDER PATHS
# ---------------------------------------------------------------------------
# All paths are relative to the project root so the app is portable.
BASE_DIR        = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR      = os.path.join(BASE_DIR, "assets")
DATA_DIR        = os.path.join(BASE_DIR, "data")
STUDENTS_DIR    = os.path.join(DATA_DIR, "students")
OUTPUT_DIR      = os.path.join(BASE_DIR, "output")
REPORT_CARDS_DIR= os.path.join(OUTPUT_DIR, "Report_Cards")
TEMPLATES_DIR   = os.path.join(BASE_DIR, "templates")

# Asset file names (place these files inside the assets/ folder)
LOGO_FILE      = os.path.join(ASSETS_DIR, "school_logo.png")
STAMP_FILE     = os.path.join(ASSETS_DIR, "school_stamp.png")
CLASS_SIG_FILE = os.path.join(ASSETS_DIR, "class_teacher_signature.png")
HEAD_SIG_FILE  = os.path.join(ASSETS_DIR, "head_teacher_signature.png")

# ---------------------------------------------------------------------------
# PDF SETTINGS
# ---------------------------------------------------------------------------
PDF_PAGE_SIZE   = "A4"          # Page size for all generated PDFs
PDF_FONT_NORMAL = "Helvetica"
PDF_FONT_BOLD   = "Helvetica-Bold"

# ---------------------------------------------------------------------------
# GUI APPEARANCE
# ---------------------------------------------------------------------------
APP_TITLE       = "School Results Management System"
APP_WIDTH       = 1100
APP_HEIGHT      = 720
THEME_PRIMARY   = "#1a3c5e"    # Dark navy — header background
THEME_SECONDARY = "#2ecc71"    # Green — action buttons
THEME_ACCENT    = "#e74c3c"    # Red — delete / warning buttons
THEME_BG        = "#f0f4f8"    # Light grey — main background
THEME_TEXT      = "#ffffff"    # White text on dark backgrounds
THEME_TEXT_DARK = "#2c3e50"    # Dark text on light backgrounds
