# =============================================================================
# subject_manager.py — Subject list management
# Licensed To: St. Lawrence Academy
# Developed By: Zacharia Achien Dutic
# Contact: +211928614674
# =============================================================================
# PURPOSE: Maintain the list of subjects.  Subjects are stored in a small
# JSON file (data/subjects.json) so they persist across sessions.
# =============================================================================

import os
import json
import logging

from config  import DEFAULT_SUBJECTS, DATA_DIR
from utils   import ensure_dirs

logger = logging.getLogger("subject_manager")

SUBJECTS_FILE = os.path.join(DATA_DIR, "subjects.json")


class SubjectManager:
    """
    Manages the subject list used system-wide.

    Subjects are stored in data/subjects.json.
    If the file does not exist the DEFAULT_SUBJECTS list from config.py is used.

    Usage:
        sm = SubjectManager()
        sm.get_subjects()        → ["English", "Mathematics", ...]
        sm.add_subject("Art")
        sm.remove_subject("CRE")
        sm.edit_subject("SST", "Social Studies")
    """

    def __init__(self):
        ensure_dirs()
        # Load or initialise the subjects file
        if not os.path.exists(SUBJECTS_FILE):
            self._save(DEFAULT_SUBJECTS)

    # -----------------------------------------------------------------------
    def _load(self) -> list[str]:
        """Read subjects from the JSON file."""
        try:
            with open(SUBJECTS_FILE, "r") as f:
                data = json.load(f)
            return data.get("subjects", DEFAULT_SUBJECTS)
        except Exception as exc:
            logger.warning("Could not read subjects file: %s. Using defaults.", exc)
            return list(DEFAULT_SUBJECTS)

    # -----------------------------------------------------------------------
    def _save(self, subjects: list[str]) -> None:
        """Write subjects to the JSON file."""
        try:
            with open(SUBJECTS_FILE, "w") as f:
                json.dump({"subjects": subjects}, f, indent=2)
            logger.info("Subjects saved: %s", subjects)
        except Exception as exc:
            logger.error("Could not save subjects: %s", exc)

    # -----------------------------------------------------------------------
    def get_subjects(self) -> list[str]:
        """Return the current list of subjects."""
        return self._load()

    # -----------------------------------------------------------------------
    def add_subject(self, name: str) -> str | None:
        """
        Add a new subject.  Returns None on success or an error string.
        """
        name = name.strip()
        if not name:
            return "Subject name cannot be blank."
        subjects = self._load()
        if name.lower() in [s.lower() for s in subjects]:
            return f"Subject '{name}' already exists."
        subjects.append(name)
        self._save(subjects)
        return None

    # -----------------------------------------------------------------------
    def remove_subject(self, name: str) -> str | None:
        """Remove a subject by name. Returns None on success or an error."""
        subjects = self._load()
        match = next((s for s in subjects if s.lower() == name.lower()), None)
        if match is None:
            return f"Subject '{name}' not found."
        subjects.remove(match)
        self._save(subjects)
        return None

    # -----------------------------------------------------------------------
    def edit_subject(self, old_name: str, new_name: str) -> str | None:
        """Rename a subject. Returns None on success or an error."""
        new_name = new_name.strip()
        if not new_name:
            return "Subject name cannot be blank."
        subjects = self._load()
        old_match = next((s for s in subjects if s.lower() == old_name.lower()), None)
        if old_match is None:
            return f"Subject '{old_name}' not found."
        if new_name.lower() in [s.lower() for s in subjects if s != old_match]:
            return f"Subject '{new_name}' already exists."
        idx = subjects.index(old_match)
        subjects[idx] = new_name
        self._save(subjects)
        return None

    # -----------------------------------------------------------------------
    def reset_to_defaults(self) -> None:
        """Restore the default subject list from config.py."""
        self._save(list(DEFAULT_SUBJECTS))
        logger.info("Subjects reset to defaults.")


# ---------------------------------------------------------------------------
# MODULE-LEVEL CONVENIENCE INSTANCE
# ---------------------------------------------------------------------------
subject_manager = SubjectManager()
