# =============================================================================
# license_manager.py — Offline License Activation System
# School Results Management System
# Developed By: Zacharia Achien Dutic
# Contact: +211928614674
# =============================================================================
# PURPOSE:
#   Manages software activation for offline, single-installation deployments.
#   On first launch the user must enter a valid Activation Code and School Name.
#   Once activated, license.dat is created and the app proceeds to login.
#
#   Public API used by main.py:
#       check_and_activate()  → returns True if license is valid, else shows
#                               Activation Window (blocks) and returns True on
#                               success or exits the app if the user cancels.
#
#   Public API used by gui.py (SettingsFrame):
#       show_license_info(parent_window)  → displays read-only license dialog
# =============================================================================

import os
import json
import re
import hashlib
import tkinter as tk
from tkinter import messagebox
from datetime import date

from config import (
    DATA_DIR,
    APP_TITLE,
    SCHOOL_NAME,
    THEME_PRIMARY,
    THEME_SECONDARY,
    THEME_ACCENT,
    THEME_BG,
    THEME_TEXT,
    THEME_TEXT_DARK,
)

# ---------------------------------------------------------------------------
# Path where the activation record is stored
# ---------------------------------------------------------------------------
LICENSE_FILE = os.path.join(DATA_DIR, "license.dat")

# ---------------------------------------------------------------------------
# Colour used for neutral / read-only labels
# ---------------------------------------------------------------------------
GREY_TEXT = "#6b7280"

# ---------------------------------------------------------------------------
# ACTIVATION CODE RULES
#
# Format:  PREFIX-YEAR-XXXX-XXXX
#   PREFIX : 2–8 uppercase letters or digits  (e.g. SLA, JUBA, SCH, STL)
#   YEAR   : 4-digit calendar year            (e.g. 2026)
#   XXXX   : exactly 4 uppercase alphanumeric (e.g. X8K4, M2P9)
#   XXXX   : exactly 4 uppercase alphanumeric (e.g. A1B2, C3D4)
#
# Additionally, the last 4-char segment must satisfy a simple checksum so
# that randomly guessed codes are rejected without needing a server call.
# ---------------------------------------------------------------------------
_CODE_PATTERN = re.compile(
    r"^([A-Z0-9]{2,8})-(\d{4})-([A-Z0-9]{4})-([A-Z0-9]{4})$"
)

# A secret salt embedded in the application — never logged or displayed.
_SALT = "ZAD-SRS-2026-OFFLINE-9#kL"


# ===========================================================================
# INTERNAL HELPERS
# ===========================================================================

def _code_checksum(prefix: str, year: str, seg1: str) -> str:
    """
    Derive the expected 4-char final segment for a given prefix/year/seg1.
    Uses SHA-256 of (prefix + year + seg1 + salt), upper-cased, first 4 chars.
    This keeps the algorithm offline and deterministic.
    """
    raw = f"{prefix}{year}{seg1}{_SALT}"
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest().upper()
    # Use chars 8..12 from the digest for variety
    return digest[8:12]


def validate_activation_code(code: str) -> bool:
    """
    Return True if *code* matches the expected format AND passes the
    internal checksum verification.  False otherwise.

    Steps:
      1. Normalise to uppercase, strip whitespace.
      2. Check regex pattern.
      3. Verify the 4th segment equals the derived checksum.
    """
    code = code.strip().upper()
    m = _CODE_PATTERN.match(code)
    if not m:
        return False

    prefix, year, seg1, seg2 = m.group(1), m.group(2), m.group(3), m.group(4)

    expected = _code_checksum(prefix, year, seg1)
    return seg2 == expected


# NOTE: generate_code() is intentionally NOT included here.
# Code generation is a developer-only operation and lives exclusively in
# the standalone tool: license_generator.py  (never shipped with the app).
# The deployed application only ever VALIDATES codes — it never generates them.

# ===========================================================================
# LICENSE FILE I/O
# ===========================================================================

def _save_license(school_name: str, activation_code: str) -> None:
    """
    Write activation data to data/license.dat as a JSON file.
    Creates the data/ directory if it does not already exist.
    """
    os.makedirs(DATA_DIR, exist_ok=True)

    payload = {
        "school_name":      school_name.strip(),
        "activation_code":  activation_code.strip().upper(),
        "activation_date":  str(date.today()),
        "status":           "activated",
    }

    with open(LICENSE_FILE, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=4)


def _load_license() -> dict | None:
    """
    Read and return the license.dat payload as a dict.
    Returns None if the file is missing, unreadable, or malformed.
    """
    if not os.path.exists(LICENSE_FILE):
        return None

    try:
        with open(LICENSE_FILE, "r", encoding="utf-8") as fh:
            data = json.load(fh)

        # Validate required keys exist and have non-empty string values
        required = ("school_name", "activation_code", "activation_date", "status")
        for key in required:
            if not isinstance(data.get(key), str) or not data[key].strip():
                return None  # corrupt or incomplete record

        # Confirm status field
        if data["status"] != "activated":
            return None

        return data

    except (json.JSONDecodeError, OSError, TypeError):
        return None


def is_activated() -> bool:
    """
    Quick check: return True if a valid, intact license.dat exists.
    """
    lic = _load_license()
    if lic is None:
        return False
    # Re-validate the stored code so tampered files are rejected
    return validate_activation_code(lic["activation_code"])


# ===========================================================================
# ACTIVATION WINDOW
# ===========================================================================

class _ActivationWindow:
    """
    Modal Tkinter window shown when the software has not been activated.
    Blocks until the user either activates successfully or clicks Exit.

    result : True  — activation succeeded
             False — user chose to exit
    """

    def __init__(self):
        self.result = False

        self.root = tk.Tk()
        self.root.title("Software Activation")
        self.root.geometry("520x480")
        self.root.resizable(False, False)
        self.root.configure(bg=THEME_BG)

        # Centre the window on screen
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x  = (sw - 520) // 2
        y  = (sh - 480) // 2
        self.root.geometry(f"520x480+{x}+{y}")

        # Prevent closing via the window's X button (force Activate or Exit)
        self.root.protocol("WM_DELETE_WINDOW", self._on_exit)

        self._build()
        self.root.mainloop()

    # -----------------------------------------------------------------------
    # UI CONSTRUCTION
    # -----------------------------------------------------------------------

    def _build(self):
        # --- Header bar ---
        header = tk.Frame(self.root, bg=THEME_PRIMARY, height=70)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header,
            text="🔑  Software Activation",
            font=("Segoe UI", 16, "bold"),
            fg=THEME_TEXT, bg=THEME_PRIMARY,
        ).pack(side="left", padx=24, pady=16)

        # --- Body card ---
        card = tk.Frame(self.root, bg="white", padx=40, pady=30)
        card.pack(fill="both", expand=True, padx=30, pady=20)

        # Application name
        tk.Label(
            card,
            text=APP_TITLE,
            font=("Segoe UI", 12, "bold"),
            bg="white", fg=THEME_PRIMARY,
        ).pack(anchor="w", pady=(0, 4))

        tk.Label(
            card,
            text="Please enter your school information and activation code\n"
                 "to unlock the software.",
            font=("Segoe UI", 9),
            bg="white", fg=GREY_TEXT, justify="left",
        ).pack(anchor="w", pady=(0, 20))

        # --- School Name field ---
        tk.Label(
            card, text="School Name *",
            font=("Segoe UI", 10, "bold"),
            bg="white", fg=THEME_TEXT_DARK,
        ).pack(anchor="w")

        self._school_var = tk.StringVar(value=SCHOOL_NAME)
        school_entry = tk.Entry(
            card,
            textvariable=self._school_var,
            font=("Segoe UI", 11),
            relief="solid", bd=1,
        )
        school_entry.pack(fill="x", ipady=6, pady=(2, 16))

        # --- Activation Code field ---
        tk.Label(
            card, text="Activation Code *",
            font=("Segoe UI", 10, "bold"),
            bg="white", fg=THEME_TEXT_DARK,
        ).pack(anchor="w")

        tk.Label(
            card,
            text="Format: PREFIX-YEAR-XXXX-XXXX  (e.g. SLA-2026-X8K4-M2P9)",
            font=("Segoe UI", 8),
            bg="white", fg=GREY_TEXT,
        ).pack(anchor="w", pady=(0, 2))

        self._code_var = tk.StringVar()
        code_entry = tk.Entry(
            card,
            textvariable=self._code_var,
            font=("Courier New", 12),
            relief="solid", bd=1,
        )
        code_entry.pack(fill="x", ipady=6, pady=(2, 24))
        code_entry.bind("<Return>", lambda _e: self._on_activate())

        # --- Status label (hidden until an attempt is made) ---
        self._status_var = tk.StringVar(value="")
        self._status_lbl = tk.Label(
            card,
            textvariable=self._status_var,
            font=("Segoe UI", 9),
            bg="white", fg=THEME_ACCENT,
        )
        self._status_lbl.pack(anchor="w", pady=(0, 12))

        # --- Buttons ---
        btn_row = tk.Frame(card, bg="white")
        btn_row.pack(fill="x")

        tk.Button(
            btn_row,
            text="✓  Activate",
            command=self._on_activate,
            bg=THEME_SECONDARY, fg=THEME_TEXT,
            font=("Segoe UI", 10, "bold"),
            relief="flat", padx=20, pady=8,
            cursor="hand2",
            activebackground=THEME_SECONDARY, activeforeground=THEME_TEXT,
        ).pack(side="left", padx=(0, 10))

        tk.Button(
            btn_row,
            text="✕  Exit",
            command=self._on_exit,
            bg=THEME_ACCENT, fg=THEME_TEXT,
            font=("Segoe UI", 10, "bold"),
            relief="flat", padx=20, pady=8,
            cursor="hand2",
            activebackground=THEME_ACCENT, activeforeground=THEME_TEXT,
        ).pack(side="left")

        # --- Footer ---
        tk.Label(
            card,
            text="This is a one-time activation. Contact your supplier for a code.",
            font=("Segoe UI", 8), fg=GREY_TEXT, bg="white",
        ).pack(side="bottom", pady=(16, 0))

        school_entry.focus_set()

    # -----------------------------------------------------------------------
    # EVENT HANDLERS
    # -----------------------------------------------------------------------

    def _on_activate(self):
        """Validate inputs and attempt activation."""
        school_name = self._school_var.get().strip()
        code        = self._code_var.get().strip()

        # --- Input validation ---
        if not school_name:
            self._show_status("⚠  School Name cannot be empty.")
            return

        if not code:
            self._show_status("⚠  Activation Code cannot be empty.")
            return

        # --- Code validation ---
        if not validate_activation_code(code):
            self._show_status("✗  Invalid Activation Code. Please check and try again.")
            return

        # --- Persist license ---
        try:
            _save_license(school_name, code)
        except OSError as exc:
            self._show_status(f"✗  Could not save license: {exc}")
            return

        # --- Success ---
        messagebox.showinfo(
            "Activation Successful",
            f"✓  Software activated successfully!\n\n"
            f"School:  {school_name}\n"
            f"Code:    {code.upper()}\n\n"
            "The application will now open.",
            parent=self.root,
        )
        self.result = True
        self.root.destroy()

    def _on_exit(self):
        """User chose to exit without activating."""
        if messagebox.askyesno(
            "Exit",
            "The software is not activated.\nAre you sure you want to exit?",
            parent=self.root,
        ):
            self.result = False
            self.root.destroy()

    def _show_status(self, message: str):
        """Display an error or status message below the code field."""
        self._status_var.set(message)


# ===========================================================================
# PUBLIC ENTRY POINT  (called from main.py)
# ===========================================================================

def check_and_activate() -> bool:
    """
    Verify license status and handle first-run activation.

    Returns:
        True  — license is valid (either already activated or just activated)
        False — should not occur; the activation window exits the process on cancel

    Called once at the very start of main.py, before show_login().
    """
    if is_activated():
        return True  # Already activated — proceed normally

    # Not activated: show the Activation Window
    win = _ActivationWindow()

    if not win.result:
        # User clicked Exit — terminate the application
        import sys
        sys.exit(0)

    return True  # Just activated — proceed to login


# ===========================================================================
# LICENSE INFO DIALOG  (called from gui.py SettingsFrame)
# ===========================================================================

def show_license_info(parent: tk.Misc) -> None:
    """
    Display a read-only modal dialog showing current license details.
    Called from the Settings / About screen inside the main dashboard.

    parent : the parent Tkinter window (for centering and grab)
    """
    lic = _load_license()

    dlg = tk.Toplevel(parent)
    dlg.title("License Information")
    dlg.geometry("460x360")
    dlg.resizable(False, False)
    dlg.configure(bg=THEME_BG)
    dlg.grab_set()
    dlg.transient(parent)

    # Centre on parent
    dlg.update_idletasks()
    px = parent.winfo_rootx() + (parent.winfo_width()  - 460) // 2
    py = parent.winfo_rooty() + (parent.winfo_height() - 360) // 2
    dlg.geometry(f"460x360+{px}+{py}")

    # --- Header ---
    hdr = tk.Frame(dlg, bg=THEME_PRIMARY, height=56)
    hdr.pack(fill="x")
    hdr.pack_propagate(False)
    tk.Label(
        hdr, text="🪪  License Information",
        font=("Segoe UI", 13, "bold"),
        fg=THEME_TEXT, bg=THEME_PRIMARY,
    ).pack(side="left", padx=20, pady=10)

    # --- Body ---
    body = tk.Frame(dlg, bg="white", padx=36, pady=28)
    body.pack(fill="both", expand=True, padx=20, pady=16)

    if lic is None:
        # Fallback if license.dat is somehow missing when this dialog opens
        tk.Label(
            body,
            text="⚠  License file not found or corrupted.\n"
                 "Please contact your supplier.",
            font=("Segoe UI", 10),
            bg="white", fg=THEME_ACCENT, justify="left",
        ).pack(anchor="w")
    else:
        rows = [
            ("School Name",      lic.get("school_name",      "—")),
            ("Activation Code",  lic.get("activation_code",  "—")),
            ("Activation Date",  lic.get("activation_date",  "—")),
            ("License Status",   lic.get("status",           "—").capitalize()),
        ]
        for label, value in rows:
            row = tk.Frame(body, bg="white")
            row.pack(fill="x", pady=6)
            tk.Label(
                row, text=f"{label}:",
                width=18, anchor="w",
                font=("Segoe UI", 10, "bold"),
                bg="white", fg=THEME_PRIMARY,
            ).pack(side="left")
            tk.Label(
                row, text=value,
                anchor="w",
                font=("Segoe UI", 10),
                bg="white", fg=THEME_TEXT_DARK,
            ).pack(side="left")

        tk.Frame(body, bg="white", height=10).pack()
        tk.Label(
            body,
            text="✓  This is a permanent, one-time activation.",
            font=("Segoe UI", 9, "italic"),
            bg="white", fg=GREY_TEXT,
        ).pack(anchor="w")

    # --- Close button ---
    tk.Button(
        dlg, text="Close",
        command=dlg.destroy,
        bg=THEME_PRIMARY, fg=THEME_TEXT,
        font=("Segoe UI", 10, "bold"),
        relief="flat", padx=20, pady=6,
        cursor="hand2",
        activebackground=THEME_PRIMARY, activeforeground=THEME_TEXT,
    ).pack(pady=(0, 16))
