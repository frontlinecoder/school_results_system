# =============================================================================
# ranking.py — Student ranking / position assignment
# Licensed To: St. Lawrence Academy
# Developed By: Zacharia Achien Dutic
# Contact: +211928614674
# =============================================================================
# PURPOSE: Assign numeric class positions (1, 2, 3 …) to students based on
# their average marks, handling ties correctly.
# =============================================================================

import logging
import pandas as pd

logger = logging.getLogger("ranking")


class RankingEngine:
    """
    Assigns class positions to students.

    Tie-handling rule: tied students share the same position number.
    The next position after a group of k tied students is skipped by k-1.
    Example: if two students share position 2, the next student is position 4.

    Usage:
        engine = RankingEngine()
        df_ranked = engine.rank(df)  # adds a "Position" column
    """

    def rank(self, df: pd.DataFrame, avg_col: str = "Average") -> pd.DataFrame:
        """
        Add a "Position" integer column to df, sorted by avg_col descending.

        Parameters
        ----------
        df : pd.DataFrame
            Must contain a column named avg_col (default "Average").
        avg_col : str
            Name of the column holding average marks.

        Returns
        -------
        pd.DataFrame
            New DataFrame sorted by position ascending, with "Position" column
            as integers.  The original DataFrame is not modified.
        """
        if avg_col not in df.columns:
            raise ValueError(f"Column '{avg_col}' not found in DataFrame.")

        # Work on a copy so we never mutate the caller's data
        result = df.copy()

        # pandas rank with method="min" gives tied students the same (lowest)
        # position number, which matches the school convention.
        # ascending=False because the highest average → position 1.
        result["Position"] = (
            result[avg_col]
            .rank(method="min", ascending=False)
            .astype(int)
        )

        # Sort the final table by position so it reads naturally top-to-bottom
        result = result.sort_values("Position").reset_index(drop=True)

        logger.info("Ranked %d students. Top average: %.2f",
                    len(result), result[avg_col].max())
        return result


# ---------------------------------------------------------------------------
# MODULE-LEVEL CONVENIENCE INSTANCE
# ---------------------------------------------------------------------------
ranker = RankingEngine()
