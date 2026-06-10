# =============================================================================
# annual.py — Multi-term / annual performance tracking
# Licensed To: St. Lawrence Academy
# Developed By: Zacharia Achien Dutic
# Contact: +211928614674
# =============================================================================
# PURPOSE: Save term averages and compute annual averages across all terms
# that have been processed.  Data is stored as lightweight CSV files.
# =============================================================================

import os
import logging
import pandas as pd
from utils import get_term_data_dir

logger = logging.getLogger("annual")

# Name of the CSV file that stores per-student term averages inside each
# term/class folder.  e.g. data/2026/Term2/Primary4/term_averages.csv
AVERAGES_FILE = "term_averages.csv"

# The three term names the system recognises
ALL_TERMS = ["Term1", "Term2", "Term3"]


class AnnualTracker:
    """
    Saves and retrieves per-student averages across terms.

    Usage:
        tracker = AnnualTracker()
        tracker.save_term_averages(df, year, term, class_name)
        annual = tracker.get_annual_data(student_name, year, class_name)
    """

    # -----------------------------------------------------------------------
    def save_term_averages(
        self,
        df: pd.DataFrame,
        year: str,
        term: str,
        class_name: str,
    ) -> None:
        """
        Persist the 'Student Name' and 'Average' columns from the processed
        results DataFrame into a CSV file for this term.

        Parameters
        ----------
        df         : Ranked/processed DataFrame containing at least
                     'Student Name' and 'Average' columns.
        year       : Academic year, e.g. "2026".
        term       : Term string, e.g. "Term 2".
        class_name : Class string, e.g. "Primary 4".
        """
        if "Student Name" not in df.columns or "Average" not in df.columns:
            logger.error("Cannot save averages — DataFrame missing required columns.")
            return

        # Build the path for this term's data folder
        term_dir  = get_term_data_dir(year, term, class_name)
        save_path = os.path.join(term_dir, AVERAGES_FILE)

        # Keep only the two essential columns
        subset = df[["Student Name", "Average"]].copy()
        subset.to_csv(save_path, index=False)
        logger.info("Saved term averages to %s (%d students).", save_path, len(subset))

    # -----------------------------------------------------------------------
    def load_term_averages(
        self,
        year: str,
        term: str,
        class_name: str,
    ) -> dict[str, float]:
        """
        Load previously saved averages for a given year/term/class.

        Returns
        -------
        dict {student_name: average}  — empty dict if no data found.
        """
        term_dir  = get_term_data_dir(year, term, class_name)
        load_path = os.path.join(term_dir, AVERAGES_FILE)

        if not os.path.exists(load_path):
            logger.info("No previous averages file at %s.", load_path)
            return {}

        try:
            df = pd.read_csv(load_path)
            result = dict(zip(df["Student Name"], df["Average"]))
            logger.info("Loaded %d averages from %s.", len(result), load_path)
            return result
        except Exception as exc:
            logger.warning("Could not load averages from %s: %s", load_path, exc)
            return {}

    # -----------------------------------------------------------------------
    def get_annual_data(
        self,
        student_name: str,
        year: str,
        class_name: str,
    ) -> dict:
        """
        Retrieve this student's averages for all three terms and calculate
        the annual average.

        Returns
        -------
        dict with keys:
            "Term 1": float or None
            "Term 2": float or None
            "Term 3": float or None
            "Annual": float or None  (mean of available terms)
        """
        annual_data: dict = {
            "Term 1": None,
            "Term 2": None,
            "Term 3": None,
            "Annual": None,
        }

        available_averages = []

        for term in ["Term 1", "Term 2", "Term 3"]:
            averages = self.load_term_averages(year, term, class_name)
            avg = averages.get(student_name)  # None if student not found
            annual_data[term] = avg
            if avg is not None:
                available_averages.append(avg)

        # Compute annual average only when at least one term exists
        if available_averages:
            annual_data["Annual"] = round(sum(available_averages) / len(available_averages), 2)

        return annual_data

    # -----------------------------------------------------------------------
    def get_all_annual_data(
        self,
        year: str,
        class_name: str,
    ) -> dict[str, dict]:
        """
        Retrieve annual data for every student found across any term.

        Returns
        -------
        dict {student_name: {"Term 1": float|None, …, "Annual": float|None}}
        """
        # Collect all student names from all available terms
        all_names: set[str] = set()
        for term in ["Term 1", "Term 2", "Term 3"]:
            averages = self.load_term_averages(year, term, class_name)
            all_names.update(averages.keys())

        result = {}
        for name in sorted(all_names):
            result[name] = self.get_annual_data(name, year, class_name)
        return result


# ---------------------------------------------------------------------------
# MODULE-LEVEL CONVENIENCE INSTANCE
# ---------------------------------------------------------------------------
annual_tracker = AnnualTracker()
