# =============================================================================
# main.py — Application entry point
# Licensed To: St. Lawrence Academy
# Developed By: Zacharia Achien Dutic
# Contact: +211928614674
# =============================================================================
# PURPOSE: Start the School Results Management System.
# Run this file with:  python main.py
#
# STARTUP FLOW:
#   1. Ensure required directories exist.
#   2. Check license status (license_manager.py).
#      - If NOT activated → show Activation Window → must activate to continue.
#      - If activated     → proceed silently.
#   3. Show the Administrator Login window (login.py).
#   4. If login succeeds  → open the main dashboard (gui.py → App).
#   5. If login fails/exit → terminate immediately without loading the app.
# =============================================================================

import sys
import os

# ---------------------------------------------------------------------------
# Ensure the script's directory is on sys.path so all local modules resolve
# correctly whether the user runs the app from inside or outside the folder.
# ---------------------------------------------------------------------------
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils import ensure_dirs
from license_manager import check_and_activate
from login import show_login


def main():
    """
    Application entry point.

    Step 1 — Create data/, output/, assets/ etc. if they don't already exist.
    Step 2 — Verify license / run activation wizard if not yet activated.
    Step 3 — Show the login window.
    Step 4 — On success, import and launch the main Tkinter App.
    """

    # --- Step 1: prepare the filesystem ---
    ensure_dirs()

    # --- Step 2: license check / first-run activation ---
    # check_and_activate() returns True when the license is valid.
    # If the user cancels activation it calls sys.exit() internally so we
    # never reach the login screen with an unlicensed copy.
    check_and_activate()

    # --- Step 3: authenticate ---
    if not show_login():
        sys.exit(0)

    # --- Step 4: open the main dashboard ---
    # Deferred import keeps the dashboard from being constructed before auth.
    from gui import App
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
