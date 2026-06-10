# =============================================================================
# utils.py — Shared helper functions
# Licensed To: St. Lawrence Academy
# Developed By: Zacharia Achien Dutic
# Contact: +211928614674
# =============================================================================
# PURPOSE: Small reusable functions that don't belong to any single module.
# Import from here to avoid code duplication across files.
# =============================================================================

import os
import logging
from datetime import datetime
from config import DATA_DIR, STUDENTS_DIR, REPORT_CARDS_DIR, OUTPUT_DIR

# ---------------------------------------------------------------------------
# LOGGING SETUP
# ---------------------------------------------------------------------------
# Log messages appear in the console and in school_results.log.
# Level INFO means normal operations are logged; DEBUG for detailed traces.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(),                          # Console output
        logging.FileHandler("school_results.log", mode="a"),  # Log file
    ]
)
logger = logging.getLogger("utils")


# ---------------------------------------------------------------------------
# FOLDER HELPERS
# ---------------------------------------------------------------------------

def ensure_dirs() -> None:
    """
    Create all required folders if they do not already exist.
    Called once at application startup so the app never crashes due to
    missing directories.
    """
    folders = [
        DATA_DIR,
        STUDENTS_DIR,
        OUTPUT_DIR,
        REPORT_CARDS_DIR,
    ]
    for folder in folders:
        os.makedirs(folder, exist_ok=True)
        logger.debug(f"Ensured directory exists: {folder}")


def get_term_data_dir(year: str, term: str, class_name: str) -> str:
    """
    Return the path where subject marks files are stored for a given
    year / term / class combination, creating the folder if needed.

    Example: data/2026/Term2/Primary4/
    """
    # Strip spaces from class name for safe folder naming (Primary 4 → Primary4)
    safe_class = class_name.replace(" ", "")
    safe_term  = term.replace(" ", "")
    path = os.path.join(DATA_DIR, str(year), safe_term, safe_class)
    os.makedirs(path, exist_ok=True)
    return path


def get_student_file(class_name: str) -> str:
    """
    Return the path to the student list Excel file for a given class.

    Example: data/students/Primary4.xlsx
    """
    safe_class = class_name.replace(" ", "")
    return os.path.join(STUDENTS_DIR, f"{safe_class}.xlsx")


def get_report_card_path(student_name: str, class_name: str, term: str, year: str) -> str:
    """
    Return the full path for a student's individual PDF report card.

    Example: output/Report_Cards/Primary4_Term2_JohnDoe.pdf
    """
    safe_name  = student_name.replace(" ", "_")
    safe_class = class_name.replace(" ", "")
    safe_term  = term.replace(" ", "")
    filename   = f"{safe_class}_{safe_term}_{safe_name}.pdf"
    return os.path.join(REPORT_CARDS_DIR, filename)


def get_output_path(filename: str) -> str:
    """
    Return the full path for a general output file (merit list, stats, etc.).
    """
    return os.path.join(OUTPUT_DIR, filename)


# ---------------------------------------------------------------------------
# DATE / TIME HELPERS
# ---------------------------------------------------------------------------

def today_str() -> str:
    """Return today's date formatted as 07 June 2026."""
    return datetime.today().strftime("%d %B %Y")


def now_timestamp() -> str:
    """Return a filename-safe timestamp like 20260607_143022."""
    return datetime.today().strftime("%Y%m%d_%H%M%S")


# ---------------------------------------------------------------------------
# PROMOTION HELPER
# ---------------------------------------------------------------------------

def get_promotion_text(class_name: str) -> str:
    """
    Return the promotion text for a given class, or an empty string for
    Primary 8 (which graduates rather than being promoted).

    class_name: e.g. "Primary 4"
    """
    # Extract the numeric part after "Primary "
    try:
        level = int(class_name.split()[-1])
    except (ValueError, IndexError):
        return ""  # Cannot determine level; return nothing safely

    if level >= 8:
        return ""  # Primary 8 — no promotion text

    next_level = level + 1
    return f"PROMOTED TO PRIMARY {next_level}"


# ---------------------------------------------------------------------------
# SAFE IMAGE LOADER (Pillow)
# ---------------------------------------------------------------------------

def load_image_safe(path: str):
    """
    Attempt to open an image with Pillow.
    Returns the PIL Image object on success, or None if the file is missing
    or unreadable.  The caller must handle the None case gracefully.
    """
    try:
        from PIL import Image
        if os.path.exists(path):
            return Image.open(path)
        else:
            logger.warning(f"Image not found: {path}")
            return None
    except Exception as exc:
        logger.warning(f"Could not load image {path}: {exc}")
        return None


# ---------------------------------------------------------------------------
# SAFE NUMBER PARSER
# ---------------------------------------------------------------------------

def safe_float(value) -> float | None:
    """
    Try to convert value to a float.
    Returns float on success, None if value is blank or non-numeric.

    Used by the validator and marks-entry screen.
    """
    if value is None:
        return None
    try:
        return float(str(value).strip())
    except (ValueError, TypeError):
        return None


# ---------------------------------------------------------------------------
# CLASS-LEVEL NUMBER EXTRACTOR
# ---------------------------------------------------------------------------

def class_level(class_name: str) -> int:
    """
    Extract the numeric level from a class name string.
    "Primary 4" → 4.   Returns 0 on failure.
    """
    try:
        return int(class_name.strip().split()[-1])
    except (ValueError, IndexError):
        return 0
