# =============================================================================
# marks_manager.py — Direct marks entry storage and retrieval
# Licensed To: St. Lawrence Academy
# Developed By: Zacharia Achien Dutic
# Contact: +211928614674
# =============================================================================
# PURPOSE: Save and load individual subject marks entered by teachers via
# the Marks Entry screen.  Each subject is stored as its own Excel file in:
#   data/YEAR/TermN/PrimaryN/<Subject>.xlsx
# =============================================================================

import os
import logging
import pandas as pd

from utils           import get_term_data_dir, ensure_dirs
from student_manager import student_manager

logger = logging.getLogger("marks_manager")


class MarksManager:
    """
    Handles reading and writing of per-subject marks files.

    Usage:
        mm = MarksManager()
        mm.save_marks(marks_dict, "English", "2026", "Term 2", "Primary 4")
        df = mm.load_marks("English", "2026", "Term 2", "Primary 4")
    """

    # -----------------------------------------------------------------------
    def _subject_path(
        self, subject: str, year: str, term: str, class_name: str
    ) -> str:
        """
        Build the full file path for a subject marks file.

        Example: data/2026/Term2/Primary4/English.xlsx
        """
        term_dir = get_term_data_dir(year, term, class_name)
        # Use subject name as filename, replacing spaces with underscores
        safe_subject = subject.replace(" ", "_")
        return os.path.join(term_dir, f"{safe_subject}.xlsx")

    # -----------------------------------------------------------------------
    def load_marks(
        self, subject: str, year: str, term: str, class_name: str
    ) -> dict[str, float | None]:
        """
        Load marks for a subject.

        Returns a dict {student_name: mark_or_None} preserving the student
        list order from student_manager.  Students not yet in the marks file
        will have a None entry.
        """
        # Start with the canonical student list for this class
        students = student_manager.get_students(class_name)
        result   = {name: None for name in students}

        path = self._subject_path(subject, year, term, class_name)
        if not os.path.exists(path):
            logger.info("No marks file yet for %s/%s/%s/%s.", year, term, class_name, subject)
            return result

        try:
            df = pd.read_excel(path)
            df.columns = df.columns.str.strip()
            df["Student Name"] = df["Student Name"].astype(str).str.strip()
            df["Marks"] = pd.to_numeric(df["Marks"], errors="coerce")

            for _, row in df.iterrows():
                name = row["Student Name"]
                if name in result:
                    result[name] = row["Marks"] if pd.notna(row["Marks"]) else None
                else:
                    # Student in the file but not in the roster — include anyway
                    result[name] = row["Marks"] if pd.notna(row["Marks"]) else None

            logger.debug("Loaded marks for %s: %d entries.", subject, len(result))
        except Exception as exc:
            logger.error("Error reading marks file %s: %s", path, exc)

        return result

    # -----------------------------------------------------------------------
    def save_marks(
        self,
        marks: dict[str, float | None],
        subject: str,
        year: str,
        term: str,
        class_name: str,
    ) -> None:
        """
        Persist marks for a subject to its Excel file.

        Parameters
        ----------
        marks : dict {student_name: mark_or_None}
        """
        ensure_dirs()
        path = self._subject_path(subject, year, term, class_name)

        rows = []
        for name, mark in marks.items():
            rows.append({
                "Student Name": name,
                "Marks": mark if mark is not None else "",
            })

        df = pd.DataFrame(rows)
        df.to_excel(path, index=False)
        logger.info("Saved %d marks for %s → %s.", len(rows), subject, path)

    # -----------------------------------------------------------------------
    def get_all_subjects_marks(
        self, year: str, term: str, class_name: str
    ) -> dict[str, dict[str, float | None]]:
        """
        Load marks for every subject in the stored files for this
        year/term/class combination.

        Returns
        -------
        dict {subject_name: {student_name: mark_or_None}}
        """
        term_dir = get_term_data_dir(year, term, class_name)
        result   = {}

        if not os.path.isdir(term_dir):
            return result

        for fname in sorted(os.listdir(term_dir)):
            if fname.endswith(".xlsx"):
                subject = fname.replace(".xlsx", "").replace("_", " ")
                result[subject] = self.load_marks(subject, year, term, class_name)

        return result

    # -----------------------------------------------------------------------
    def list_available_subjects(
        self, year: str, term: str, class_name: str
    ) -> list[str]:
        """
        Return the list of subjects for which a marks file exists.
        """
        term_dir = get_term_data_dir(year, term, class_name)
        if not os.path.isdir(term_dir):
            return []
        return [
            f.replace(".xlsx", "").replace("_", " ")
            for f in sorted(os.listdir(term_dir))
            if f.endswith(".xlsx")
        ]

    # -----------------------------------------------------------------------
    def get_dashboard_stats(
        self, year: str, term: str, class_name: str
    ) -> dict:
        """
        Compute quick dashboard statistics from stored marks without
        running the full processing pipeline.

        Returns dict with keys: students, subjects, class_avg, highest, lowest.
        """
        all_marks = self.get_all_subjects_marks(year, term, class_name)
        students  = student_manager.get_students(class_name)

        # Build per-student averages from whatever marks exist
        per_student_avgs = {}
        for name in students:
            marks = [
                m for subj_marks in all_marks.values()
                if (m := subj_marks.get(name)) is not None
            ]
            if marks:
                per_student_avgs[name] = sum(marks) / len(marks)

        stats: dict = {
            "students":   len(students),
            "subjects":   len(all_marks),
            "class_avg":  None,
            "highest":    None,
            "lowest":     None,
            "top_student":    "—",
            "bottom_student": "—",
        }

        if per_student_avgs:
            avgs = list(per_student_avgs.values())
            stats["class_avg"] = round(sum(avgs) / len(avgs), 2)
            stats["highest"]   = round(max(avgs), 2)
            stats["lowest"]    = round(min(avgs), 2)
            stats["top_student"]    = max(per_student_avgs, key=per_student_avgs.get)
            stats["bottom_student"] = min(per_student_avgs, key=per_student_avgs.get)

        return stats


# ---------------------------------------------------------------------------
# MODULE-LEVEL CONVENIENCE INSTANCE
# ---------------------------------------------------------------------------
marks_manager = MarksManager()
