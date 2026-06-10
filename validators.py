# =============================================================================
# validators.py — Input and data validation
# Licensed To: St. Lawrence Academy
# Developed By: Zacharia Achien Dutic
# Contact: +211928614674
# =============================================================================
# PURPOSE: All validation logic lives here.  Functions return either None
# (no error) or a human-readable error string.  The GUI calls these and
# shows the returned message in a dialog.
# =============================================================================

import logging
import pandas as pd
from config import MIN_MARK, MAX_MARK

logger = logging.getLogger("validators")


# ---------------------------------------------------------------------------
# EXCEL UPLOAD VALIDATORS
# ---------------------------------------------------------------------------

def validate_excel_sheets(workbook_path: str) -> str | None:
    """
    Check that the uploaded workbook contains exactly the required sheets
    ('Info' and 'Results').

    Returns None if OK, or an error string if something is wrong.
    """
    try:
        xl = pd.ExcelFile(workbook_path)
        missing = []
        for required in ("Info", "Results"):
            if required not in xl.sheet_names:
                missing.append(required)
        if missing:
            return f"Missing sheet(s) in workbook: {', '.join(missing)}."
        return None
    except Exception as exc:
        return f"Cannot open workbook: {exc}"


def validate_info_sheet(info_df: pd.DataFrame, selected_class: str) -> str | None:
    """
    Validate the Info sheet and check that the class matches the GUI selection.

    Parameters
    ----------
    info_df        : DataFrame with columns 'Field' and 'Value'.
    selected_class : The class the user chose in the dropdown.
    """
    # Build a dict from the Info sheet: {"School": "...", "Class": "...", ...}
    try:
        info_dict = dict(zip(info_df.iloc[:, 0].str.strip(),
                             info_df.iloc[:, 1].astype(str).str.strip()))
    except Exception as exc:
        return f"Info sheet format error: {exc}"

    # Verify required fields exist
    required_fields = ("School", "Class", "Term", "Year")
    missing = [f for f in required_fields if f not in info_dict]
    if missing:
        return f"Info sheet is missing field(s): {', '.join(missing)}."

    # Verify class matches GUI selection
    sheet_class = info_dict.get("Class", "")
    if sheet_class.strip().lower() != selected_class.strip().lower():
        return (
            f"Class mismatch!\n"
            f"You selected '{selected_class}' but the workbook says '{sheet_class}'.\n"
            f"Please choose the correct class or use the correct file."
        )
    return None


def validate_results_sheet(results_df: pd.DataFrame) -> str | None:
    """
    Validate the Results sheet structure and data.

    Checks:
    - At least one subject column exists (besides 'Student Name').
    - No blank student names.
    - All mark cells are numeric.
    - Marks are within the valid range (MIN_MARK … MAX_MARK).

    Returns None if valid, or a descriptive error string.
    """
    if results_df.empty:
        return "Results sheet is empty — no student data found."

    if "Student Name" not in results_df.columns:
        return "Results sheet is missing the 'Student Name' column."

    # Subject columns = everything except 'Student Name'
    subject_cols = [c for c in results_df.columns if c != "Student Name"]
    if not subject_cols:
        return "Results sheet has no subject columns."

    errors = []

    for idx, row in results_df.iterrows():
        row_num = idx + 2  # Excel row number (1-indexed, plus header)

        # Check for blank student name
        name = str(row.get("Student Name", "")).strip()
        if not name or name.lower() == "nan":
            errors.append(f"Row {row_num}: Student name is blank.")
            continue

        # Check each subject mark
        for subject in subject_cols:
            val = row[subject]
            # Treat blank / NaN as an error
            if pd.isna(val) or str(val).strip() == "":
                errors.append(f"Row {row_num} ({name}): Mark for '{subject}' is blank.")
                continue
            # Must be numeric
            try:
                mark = float(val)
            except (ValueError, TypeError):
                errors.append(
                    f"Row {row_num} ({name}): Mark for '{subject}' is not a number ('{val}')."
                )
                continue
            # Must be in valid range
            if not (MIN_MARK <= mark <= MAX_MARK):
                errors.append(
                    f"Row {row_num} ({name}): Mark for '{subject}' ({mark}) "
                    f"is outside valid range {MIN_MARK}–{MAX_MARK}."
                )

    if errors:
        # Show at most 10 errors to avoid flooding the screen
        shown = errors[:10]
        if len(errors) > 10:
            shown.append(f"… and {len(errors) - 10} more error(s). Please fix the file.")
        return "\n".join(shown)

    return None


# ---------------------------------------------------------------------------
# MARKS-ENTRY VALIDATORS (used by the direct-entry screen)
# ---------------------------------------------------------------------------

def validate_single_mark(value: str) -> str | None:
    """
    Validate a single mark string entered by the teacher in the entry grid.

    Returns None if the value is acceptable (including blank/empty which
    means 'not yet entered'), or an error string.
    """
    stripped = str(value).strip()

    # Allow blank — it means the teacher hasn't entered the mark yet.
    # The caller decides whether blanks are warnings or errors.
    if not stripped or stripped.lower() == "nan":
        return None  # Blank is handled at the "generate" stage

    try:
        mark = float(stripped)
    except (ValueError, TypeError):
        return f"'{value}' is not a valid number."

    if mark < MIN_MARK:
        return f"Mark {mark} is below the minimum ({MIN_MARK})."
    if mark > MAX_MARK:
        return f"Mark {mark} exceeds the maximum ({MAX_MARK})."

    return None  # All good


def validate_student_name(name: str, existing_names: list[str] = None) -> str | None:
    """
    Validate a student name for the Student Management screen.

    Checks:
    - Not blank.
    - Not a duplicate (if existing_names provided).
    """
    stripped = name.strip()
    if not stripped:
        return "Student name cannot be blank."
    if existing_names and stripped.lower() in [n.lower() for n in existing_names]:
        return f"A student named '{stripped}' already exists in this class."
    return None
