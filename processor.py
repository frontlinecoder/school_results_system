# =============================================================================
# processor.py — Core results processing engine
# Licensed To: St. Lawrence Academy
# Developed By: Zacharia Achien Dutic
# Contact: +211928614674
# =============================================================================
# CHANGES FROM PREVIOUS VERSION:
#   - Removed per-subject Grade column computation entirely
#     (grades/remarks are now generated on-the-fly inside reports.py)
#   - "Student" → "Pupil" in log messages
#   - Annual data lookup vectorised to avoid slow row-by-row loop
#   - DataFrame operations consolidated to reduce memory copies
# =============================================================================

import os
import logging
import pandas as pd

from config   import DEFAULT_SUBJECTS, SCHOOL_NAME
from grading  import grader
from ranking  import ranker
from annual   import annual_tracker
from utils    import get_term_data_dir, get_student_file

logger = logging.getLogger("processor")


class ResultsProcessor:
    """
    Central processing class.

    Two public entry points:
    1. process_from_excel(path, class_name)  — uploaded workbook
    2. process_from_stored(year, term, class_name) — per-subject files
    """

    # -----------------------------------------------------------------------
    # ENTRY POINT 1: Excel upload
    # -----------------------------------------------------------------------

    def process_from_excel(self, workbook_path: str, selected_class: str):
        """
        Read an Excel workbook, validate, process, and return results.

        Returns
        -------
        (df_ranked, metadata)
        """
        logger.info("Processing Excel workbook: %s", workbook_path)

        # Read Info sheet
        info_df = pd.read_excel(workbook_path, sheet_name="Info", header=None)
        info    = dict(zip(
            info_df.iloc[:, 0].astype(str).str.strip(),
            info_df.iloc[:, 1].astype(str).str.strip(),
        ))

        school = info.get("School", SCHOOL_NAME)
        class_ = info.get("Class", selected_class)
        term   = info.get("Term", "")
        year   = info.get("Year", "")

        # Read Results sheet
        results_df = pd.read_excel(workbook_path, sheet_name="Results")
        results_df.columns = results_df.columns.str.strip()

        # Drop blank-name rows
        results_df = results_df.dropna(subset=["Student Name"])
        results_df = results_df[
            results_df["Student Name"].astype(str).str.strip() != ""
        ].copy()

        # Subject columns
        subject_cols = [c for c in results_df.columns if c != "Student Name"]
        if not subject_cols:
            raise ValueError("No subject columns found in the Results sheet.")

        # Coerce marks to numeric
        for col in subject_cols:
            results_df[col] = pd.to_numeric(results_df[col], errors="coerce")

        metadata = {
            "school":   school,
            "class":    class_,
            "term":     term,
            "year":     year,
            "subjects": subject_cols,
        }

        df_ranked = self._compute(results_df, subject_cols, year, term, class_)
        annual_tracker.save_term_averages(df_ranked, year, term, class_)
        return df_ranked, metadata

    # -----------------------------------------------------------------------
    # ENTRY POINT 2: Stored per-subject files
    # -----------------------------------------------------------------------

    def process_from_stored(self, year: str, term: str, class_name: str):
        """
        Merge all per-subject Excel files and compute full results.

        Returns
        -------
        (df_ranked, metadata, warnings)
        """
        logger.info("Processing stored marks: %s / %s / %s", year, term, class_name)

        term_dir = get_term_data_dir(year, term, class_name)
        warnings = []

        # Find subject files
        subject_files = [
            f for f in os.listdir(term_dir)
            if f.endswith(".xlsx") and f != "term_averages.csv"
        ]
        if not subject_files:
            raise ValueError(
                f"No subject mark files found in:\n{term_dir}\n\n"
                "Please enter marks first using the Marks Entry screen."
            )

        # Load canonical student list
        student_file = get_student_file(class_name)
        all_students = None
        if os.path.exists(student_file):
            try:
                sdf = pd.read_excel(student_file)
                all_students = sdf["Student Name"].astype(str).str.strip().tolist()
            except Exception as exc:
                warnings.append(f"Could not read student list: {exc}")
        else:
            warnings.append(
                f"Student list file not found ({student_file}). "
                "Using names from mark files."
            )

        # Merge subject files
        merged       = None
        subject_cols = []

        for fname in sorted(subject_files):
            subject_name = fname.replace(".xlsx", "").replace("_", " ")
            fpath = os.path.join(term_dir, fname)

            try:
                sub_df = pd.read_excel(fpath)
                sub_df.columns = sub_df.columns.str.strip()

                if "Student Name" not in sub_df.columns or "Marks" not in sub_df.columns:
                    warnings.append(
                        f"'{fname}' missing 'Student Name' or 'Marks' column — skipped."
                    )
                    continue

                sub_df = sub_df[["Student Name", "Marks"]].copy()
                sub_df["Student Name"] = sub_df["Student Name"].astype(str).str.strip()
                sub_df["Marks"]        = pd.to_numeric(sub_df["Marks"], errors="coerce")
                sub_df                 = sub_df.rename(columns={"Marks": subject_name})

                merged = sub_df if merged is None else pd.merge(
                    merged, sub_df, on="Student Name", how="outer"
                )
                subject_cols.append(subject_name)

            except Exception as exc:
                warnings.append(f"Could not read '{fname}': {exc}")

        if merged is None or merged.empty:
            raise ValueError("No usable mark data could be loaded.")

        # Reorder rows to match canonical student list
        if all_students:
            merged["Student Name"] = pd.Categorical(
                merged["Student Name"], categories=all_students, ordered=True
            )
            merged = merged.sort_values("Student Name").reset_index(drop=True)
            merged["Student Name"] = merged["Student Name"].astype(str)

        metadata = {
            "school":   SCHOOL_NAME,
            "class":    class_name,
            "term":     term,
            "year":     year,
            "subjects": subject_cols,
        }

        df_ranked = self._compute(merged, subject_cols, year, term, class_name)
        annual_tracker.save_term_averages(df_ranked, year, term, class_name)
        return df_ranked, metadata, warnings

    # -----------------------------------------------------------------------
    # INTERNAL: Shared computation pipeline
    # -----------------------------------------------------------------------

    def _compute(self, df: pd.DataFrame, subject_cols: list,
                 year: str, term: str, class_name: str) -> pd.DataFrame:
        """
        Calculate totals, averages, comments, positions, and annual data.

        NOTE: Grade columns are NOT computed here any more.
        Remarks are generated on-the-fly in reports.py so this pipeline
        stays fast and the DataFrame stays lean.
        """
        df = df.copy()
        df["Student Name"] = df["Student Name"].astype(str).str.strip()

        # Total and Average
        df["Total"]   = df[subject_cols].sum(axis=1)
        n_subjects    = len(subject_cols)
        df["Average"] = (df["Total"] / n_subjects).round(2)

        # Teacher comment (based on overall average)
        df["Comment"] = df["Average"].apply(grader.get_comment)

        # Ranking
        df = ranker.rank(df, avg_col="Average")

        # ── Annual performance — vectorised lookup ──────────────────────────
        # Load all three terms' saved averages once (each is a name→avg dict)
        term_data = {
            t: annual_tracker.load_term_averages(year, t, class_name)
            for t in ("Term 1", "Term 2", "Term 3")
        }

        for term_label, avgs_dict in term_data.items():
            col_name = f"{term_label} Avg"
            # map() is faster than apply() for a simple dict lookup
            df[col_name] = df["Student Name"].map(avgs_dict)

        # Annual average = mean of whichever terms are non-null, per row
        term_avg_cols = ["Term 1 Avg", "Term 2 Avg", "Term 3 Avg"]
        df["Annual Avg"] = df[term_avg_cols].mean(axis=1, skipna=True).round(2)
        # Set Annual Avg to None if ALL three terms are missing
        all_missing = df[term_avg_cols].isna().all(axis=1)
        df.loc[all_missing, "Annual Avg"] = None

        logger.info(
            "Computed %d pupils, %d subjects. Top avg: %.2f",
            len(df), n_subjects, df["Average"].max(),
        )
        return df


# Module-level convenience instance
processor = ResultsProcessor()
