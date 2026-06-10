# =============================================================================
# grading.py — Grading and teacher-comment logic
# Licensed To: St. Lawrence Academy
# Developed By: Zacharia Achien Dutic
# Contact: +211928614674
# =============================================================================
# PURPOSE: Convert numeric marks into letter grades and auto-generate
# teacher comments.  All thresholds are read from config.py so this file
# never needs to be touched when the school changes its grading policy.
# =============================================================================

import logging
from config import GRADING_SCALE, COMMENTS_SCALE

logger = logging.getLogger("grading")


class GradingEngine:
    """
    Encapsulates all grading and comment logic.

    Usage:
        engine = GradingEngine()
        grade   = engine.get_grade(78)       # → "B"
        comment = engine.get_comment(72.5)   # → "Very good work..."
    """

    def __init__(self):
        # Sort both scales descending by threshold so the first match wins.
        # This is defensive: config.py already orders them, but sorting here
        # ensures correctness even if someone accidentally mis-orders the lists.
        self.grade_scale   = sorted(GRADING_SCALE,   key=lambda x: x[0], reverse=True)
        self.comment_scale = sorted(COMMENTS_SCALE,  key=lambda x: x[0], reverse=True)
        logger.debug("GradingEngine initialised with %d grade bands and %d comment bands.",
                     len(self.grade_scale), len(self.comment_scale))

    # -----------------------------------------------------------------------
    def get_grade(self, mark: float) -> str:
        """
        Return the letter grade for a single numeric mark.

        Parameters
        ----------
        mark : float
            A student's mark for one subject (0–100).

        Returns
        -------
        str
            Grade letter, e.g. "A", "B", "C", "D", or "F".
        """
        for threshold, letter in self.grade_scale:
            if mark >= threshold:
                return letter
        # Fallback — should never reach here if config has a 0-threshold entry
        logger.warning("Mark %s did not match any grade band; defaulting to F.", mark)
        return "F"

    # -----------------------------------------------------------------------
    def get_comment(self, average: float) -> str:
        """
        Return an auto-generated teacher comment based on a student's average.

        Parameters
        ----------
        average : float
            The student's average mark across all subjects.

        Returns
        -------
        str
            A teacher comment string.
        """
        for threshold, comment in self.comment_scale:
            if average >= threshold:
                return comment
        # Fallback
        logger.warning("Average %s did not match any comment band.", average)
        return "Needs significant improvement."

    # -----------------------------------------------------------------------
    def grade_row(self, subject_marks: dict) -> dict:
        """
        Grade every subject in a dictionary of {subject: mark} pairs.

        Parameters
        ----------
        subject_marks : dict
            e.g. {"English": 80, "Math": 72, "Science": 65}

        Returns
        -------
        dict
            e.g. {"English": "A", "Math": "B", "Science": "C"}
        """
        return {subject: self.get_grade(mark) for subject, mark in subject_marks.items()}


# ---------------------------------------------------------------------------
# MODULE-LEVEL CONVENIENCE INSTANCE
# ---------------------------------------------------------------------------
# Other modules can do:  from grading import grader
# instead of creating their own GradingEngine each time.
grader = GradingEngine()
