# =============================================================================
# student_manager.py — Student list CRUD operations
# Licensed To: St. Lawrence Academy
# Developed By: Zacharia Achien Dutic
# Contact: +211928614674
# =============================================================================
# PURPOSE: Add, edit, delete, and list students for each class.
# Students are stored in data/students/PrimaryN.xlsx files.
# =============================================================================

import os
import logging
import pandas as pd

from utils import get_student_file, ensure_dirs

logger = logging.getLogger("student_manager")


class StudentManager:
    """
    Manages the student roster for each class.

    All methods take a class_name string (e.g. "Primary 4") and interact
    with the corresponding Excel file in data/students/.
    """

    # -----------------------------------------------------------------------
    def _load(self, class_name: str) -> list[str]:
        """
        Load the student list for a class from its Excel file.
        Returns a list of student name strings.
        Returns an empty list if the file does not exist yet.
        """
        path = get_student_file(class_name)
        if not os.path.exists(path):
            return []
        try:
            df = pd.read_excel(path)
            names = df["Student Name"].astype(str).str.strip().tolist()
            # Remove any accidental blank entries
            names = [n for n in names if n and n.lower() != "nan"]
            return names
        except Exception as exc:
            logger.error("Could not load student file for %s: %s", class_name, exc)
            return []

    # -----------------------------------------------------------------------
    def _save(self, class_name: str, names: list[str]) -> None:
        """
        Persist the student list back to its Excel file.
        Duplicates are removed and names are title-cased before saving.
        """
        ensure_dirs()
        path = get_student_file(class_name)
        # Deduplicate while preserving order
        seen   = set()
        unique = []
        for name in names:
            key = name.strip().lower()
            if key and key not in seen:
                seen.add(key)
                unique.append(name.strip())

        df = pd.DataFrame({"Student Name": unique})
        df.to_excel(path, index=False)
        logger.info("Saved %d students for %s to %s.", len(unique), class_name, path)

    # -----------------------------------------------------------------------
    def get_students(self, class_name: str) -> list[str]:
        """Return the full student list for a class (in saved order)."""
        return self._load(class_name)

    # -----------------------------------------------------------------------
    def add_student(self, class_name: str, student_name: str) -> str | None:
        """
        Add a new student to the class list.

        Returns None on success, or an error string if validation fails.
        """
        from validators import validate_student_name  # local import avoids circular
        names = self._load(class_name)
        error = validate_student_name(student_name, existing_names=names)
        if error:
            return error

        names.append(student_name.strip())
        self._save(class_name, names)
        return None

    # -----------------------------------------------------------------------
    def edit_student(
        self,
        class_name: str,
        old_name: str,
        new_name: str,
    ) -> str | None:
        """
        Rename a student in the class list.

        Returns None on success, or an error string.
        """
        from validators import validate_student_name
        names = self._load(class_name)

        if old_name not in names:
            return f"Student '{old_name}' not found in {class_name}."

        # Validate the new name (exclude the old name from duplicate check)
        other_names = [n for n in names if n != old_name]
        error = validate_student_name(new_name, existing_names=other_names)
        if error:
            return error

        idx = names.index(old_name)
        names[idx] = new_name.strip()
        self._save(class_name, names)
        logger.info("Renamed student '%s' → '%s' in %s.", old_name, new_name, class_name)
        return None

    # -----------------------------------------------------------------------
    def delete_student(self, class_name: str, student_name: str) -> str | None:
        """
        Remove a student from the class list.

        Returns None on success, or an error string.
        """
        names = self._load(class_name)
        if student_name not in names:
            return f"Student '{student_name}' not found in {class_name}."
        names.remove(student_name)
        self._save(class_name, names)
        logger.info("Deleted student '%s' from %s.", student_name, class_name)
        return None

    # -----------------------------------------------------------------------
    def count(self, class_name: str) -> int:
        """Return the number of students registered in a class."""
        return len(self._load(class_name))


# ---------------------------------------------------------------------------
# MODULE-LEVEL CONVENIENCE INSTANCE
# ---------------------------------------------------------------------------
student_manager = StudentManager()
