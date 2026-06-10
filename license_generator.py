# =============================================================================
# license_generator.py — Offline License Key Generator
# School Results Management System
# Developed By: Zacharia Achien Dutic  |  Contact: +211928614674
# =============================================================================
# PURPOSE:
#   Standalone developer tool for generating and validating activation codes.
#   Run this separately — it is NEVER shipped with the deployed application.
#
#   Features:
#     • Generate codes from school name / prefix / year
#     • Validate any existing code
#     • Copy generated code to clipboard
#     • Issued-codes log saved to issued_licenses.json
#     • View full issuance history
#
# Usage:
#     python license_generator.py
# =============================================================================

import os
import re
import json
import hashlib
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, datetime

# ---------------------------------------------------------------------------
# MUST MATCH license_manager.py EXACTLY — changing this breaks all old codes
# ---------------------------------------------------------------------------
_SALT        = "ZAD-SRS-2026-OFFLINE-9#kL"
_CODE_PATTERN = re.compile(r"^([A-Z0-9]{2,8})-(\d{4})-([A-Z0-9]{4})-([A-Z0-9]{4})$")

# ---------------------------------------------------------------------------
# Local log file — keeps a record of every code issued
# ---------------------------------------------------------------------------
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "issued_licenses.json")

# ---------------------------------------------------------------------------
# UI colours — intentionally different from the main app so there's no
# confusion between the generator tool and the deployed software
# ---------------------------------------------------------------------------
BG          = "#0f172a"   # Deep slate background
CARD        = "#1e293b"   # Card surface
BORDER      = "#334155"   # Subtle borders
ACCENT      = "#38bdf8"   # Sky blue — primary action
ACCENT_DARK = "#0284c7"   # Darker sky for hover/active
GREEN       = "#4ade80"   # Valid / success
RED         = "#f87171"   # Invalid / error
AMBER       = "#fbbf24"   # Warning
TEXT        = "#f1f5f9"   # Primary text
MUTED       = "#94a3b8"   # Secondary text
WHITE       = "#ffffff"

FONT_BODY   = ("Segoe UI", 10)
FONT_BOLD   = ("Segoe UI", 10, "bold")
FONT_TITLE  = ("Segoe UI", 14, "bold")
FONT_CODE   = ("Courier New", 13, "bold")
FONT_SMALL  = ("Segoe UI", 8)


# ===========================================================================
# CORE ALGORITHM  (mirrors license_manager.py exactly)
# ===========================================================================

def _code_checksum(prefix: str, year: str, seg1: str) -> str:
    raw    = f"{prefix}{year}{seg1}{_SALT}"
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest().upper()
    return digest[8:12]


def generate_code(prefix: str, year: str | None = None) -> str:
    """Generate a valid activation code for a given school prefix + year."""
    if year is None:
        year = str(date.today().year)
    prefix = prefix.strip().upper()
    raw1   = f"{prefix}{year}{_SALT}-SEG1"
    seg1   = hashlib.sha256(raw1.encode()).hexdigest().upper()[4:8]
    seg2   = _code_checksum(prefix, year, seg1)
    return f"{prefix}-{year}-{seg1}-{seg2}"


def validate_code(code: str) -> bool:
    """Return True if code passes format check and checksum."""
    code = code.strip().upper()
    m    = _CODE_PATTERN.match(code)
    if not m:
        return False
    prefix, year, seg1, seg2 = m.group(1), m.group(2), m.group(3), m.group(4)
    return seg2 == _code_checksum(prefix, year, seg1)


def derive_prefix(school_name: str) -> str:
    """
    Auto-derive a 2–6 char prefix from the school name.
    Uses initials if multiple words, or first 4 chars if single word.
    Examples:
        "St. Lawrence Academy"   → SLA
        "Juba Academy"           → JA
        "Nile Star School"       → NSS
        "Victory"                → VICT
    """
    words = [w for w in re.split(r"[\s\.]+", school_name.strip()) if w]
    if len(words) >= 2:
        prefix = "".join(w[0] for w in words if w[0].isalpha())[:6]
    else:
        prefix = re.sub(r"[^A-Za-z0-9]", "", words[0] if words else "SCH")[:4]
    return prefix.upper() or "SCH"


# ===========================================================================
# LOG HELPERS
# ===========================================================================

def _load_log() -> list:
    if not os.path.exists(LOG_FILE):
        return []
    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def _save_log(records: list) -> None:
    with open(LOG_FILE, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2)


def _append_log(school_name: str, prefix: str, year: str, code: str) -> None:
    records = _load_log()
    records.append({
        "issued_at":   datetime.now().strftime("%Y-%m-%d %H:%M"),
        "school_name": school_name.strip(),
        "prefix":      prefix.upper(),
        "year":        year,
        "code":        code,
    })
    _save_log(records)


# ===========================================================================
# MAIN APPLICATION WINDOW
# ===========================================================================

class LicenseGeneratorApp(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("License Key Generator — School Results System")
        self.geometry("680x640")
        self.configure(bg=BG)
        self.resizable(False, False)
        self._center()
        self._build()

    def _center(self):
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        x  = (sw - 680) // 2
        y  = (sh - 640) // 2
        self.geometry(f"680x640+{x}+{y}")

    # -----------------------------------------------------------------------
    # BUILD UI
    # -----------------------------------------------------------------------

    def _build(self):
        # ── Top header bar ──────────────────────────────────────────────────
        hdr = tk.Frame(self, bg=ACCENT_DARK, height=64)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        tk.Label(hdr, text="🔑  License Key Generator",
                 font=FONT_TITLE, bg=ACCENT_DARK, fg=WHITE).pack(side="left", padx=20, pady=14)
        tk.Label(hdr, text="School Results Management System",
                 font=FONT_SMALL, bg=ACCENT_DARK, fg="#bae6fd").pack(side="right", padx=20)

        # ── Tab bar ─────────────────────────────────────────────────────────
        self._tab_frame = tk.Frame(self, bg=CARD, height=40)
        self._tab_frame.pack(fill="x")
        self._tab_frame.pack_propagate(False)

        self._tab_btns = {}
        for label in ("Generate", "Validate", "History"):
            btn = tk.Button(
                self._tab_frame, text=label,
                font=FONT_BOLD, bd=0, relief="flat",
                padx=24, pady=8, cursor="hand2",
                command=lambda l=label: self._switch_tab(l),
            )
            btn.pack(side="left")
            self._tab_btns[label] = btn

        # ── Content area ─────────────────────────────────────────────────────
        self._content = tk.Frame(self, bg=BG)
        self._content.pack(fill="both", expand=True)

        self._pages = {}
        self._pages["Generate"] = GenerateTab(self._content, self)
        self._pages["Validate"] = ValidateTab(self._content, self)
        self._pages["History"]  = HistoryTab(self._content, self)

        # ── Status bar ───────────────────────────────────────────────────────
        status = tk.Frame(self, bg=BORDER, height=28)
        status.pack(fill="x", side="bottom")
        status.pack_propagate(False)
        self._status_var = tk.StringVar(value="Ready")
        tk.Label(status, textvariable=self._status_var,
                 font=FONT_SMALL, bg=BORDER, fg=MUTED).pack(side="left", padx=12, pady=4)
        tk.Label(status, text="Zacharia Achien Dutic  |  +211928614674",
                 font=FONT_SMALL, bg=BORDER, fg=MUTED).pack(side="right", padx=12, pady=4)

        # Start on Generate tab
        self._switch_tab("Generate")

    def _switch_tab(self, name: str):
        # Style all tab buttons
        for label, btn in self._tab_btns.items():
            if label == name:
                btn.configure(bg=ACCENT, fg=WHITE)
            else:
                btn.configure(bg=CARD, fg=MUTED)

        # Hide all pages, show selected
        for label, page in self._pages.items():
            page.pack_forget()
        self._pages[name].pack(fill="both", expand=True)

        # Refresh history when switching to it
        if name == "History":
            self._pages["History"].refresh()

    def set_status(self, msg: str):
        self._status_var.set(msg)


# ===========================================================================
# GENERATE TAB
# ===========================================================================

class GenerateTab(tk.Frame):

    def __init__(self, parent, app: LicenseGeneratorApp):
        super().__init__(parent, bg=BG, padx=40, pady=30)
        self.app = app
        self._build()

    def _build(self):
        # School name
        _label(self, "School Name")
        self._school_var = tk.StringVar()
        self._school_var.trace_add("write", self._on_school_change)
        _entry(self, self._school_var).pack(fill="x", ipady=7, pady=(2, 18))

        # Prefix row
        row = tk.Frame(self, bg=BG)
        row.pack(fill="x")

        left = tk.Frame(row, bg=BG)
        left.pack(side="left", fill="x", expand=True, padx=(0, 10))
        _label(left, "Prefix  (auto-derived, editable)")
        self._prefix_var = tk.StringVar()
        _entry(left, self._prefix_var, font=("Courier New", 12, "bold")).pack(fill="x", ipady=7, pady=(2, 0))

        right = tk.Frame(row, bg=BG)
        right.pack(side="left", fill="x", expand=True)
        _label(right, "Year")
        self._year_var = tk.StringVar(value=str(date.today().year))
        _entry(right, self._year_var).pack(fill="x", ipady=7, pady=(2, 0))

        tk.Frame(self, bg=BG, height=20).pack()

        # Generate button
        tk.Button(
            self, text="⚡  Generate Activation Code",
            command=self._generate,
            bg=ACCENT, fg=WHITE,
            font=("Segoe UI", 11, "bold"),
            relief="flat", padx=20, pady=10,
            cursor="hand2", activebackground=ACCENT_DARK, activeforeground=WHITE,
        ).pack(fill="x")

        tk.Frame(self, bg=BG, height=24).pack()

        # Result card
        result_card = tk.Frame(self, bg=CARD, padx=24, pady=20)
        result_card.pack(fill="x")

        tk.Label(result_card, text="Generated Code",
                 font=FONT_BOLD, bg=CARD, fg=MUTED).pack(anchor="w")

        self._code_var = tk.StringVar(value="—")
        code_lbl = tk.Label(
            result_card,
            textvariable=self._code_var,
            font=FONT_CODE, bg=CARD, fg=GREEN,
            pady=10,
        )
        code_lbl.pack(anchor="w", pady=(4, 12))

        btn_row = tk.Frame(result_card, bg=CARD)
        btn_row.pack(fill="x")

        tk.Button(
            btn_row, text="📋  Copy to Clipboard",
            command=self._copy,
            bg=BORDER, fg=TEXT,
            font=FONT_BOLD, relief="flat",
            padx=14, pady=6, cursor="hand2",
            activebackground=ACCENT, activeforeground=WHITE,
        ).pack(side="left", padx=(0, 10))

        tk.Button(
            btn_row, text="💾  Save to Log",
            command=self._save_to_log,
            bg=BORDER, fg=TEXT,
            font=FONT_BOLD, relief="flat",
            padx=14, pady=6, cursor="hand2",
            activebackground=GREEN, activeforeground=WHITE,
        ).pack(side="left")

        self._saved_lbl = tk.Label(result_card, text="", font=FONT_SMALL, bg=CARD, fg=GREEN)
        self._saved_lbl.pack(anchor="w", pady=(6, 0))

        # Tip
        tk.Frame(self, bg=BG, height=20).pack()
        tk.Label(
            self,
            text="💡  Tip: The same prefix + year always produces the same code.\n"
                 "    Keep issued_licenses.json as your record — you can re-generate any time.",
            font=FONT_SMALL, bg=BG, fg=MUTED, justify="left",
        ).pack(anchor="w")

        self._last_code  = None
        self._last_school = None

    # -----------------------------------------------------------------------

    def _on_school_change(self, *_):
        """Auto-fill prefix when school name is typed."""
        name = self._school_var.get()
        if name.strip():
            self._prefix_var.set(derive_prefix(name))

    def _generate(self):
        school = self._school_var.get().strip()
        prefix = self._prefix_var.get().strip().upper()
        year   = self._year_var.get().strip()

        if not school:
            messagebox.showwarning("Missing Field", "Please enter a School Name.", parent=self)
            return
        if not prefix or not re.match(r"^[A-Z0-9]{2,8}$", prefix):
            messagebox.showwarning("Invalid Prefix",
                "Prefix must be 2–8 uppercase letters/digits (e.g. SLA, JUBA).", parent=self)
            return
        if not re.match(r"^\d{4}$", year):
            messagebox.showwarning("Invalid Year", "Year must be a 4-digit number.", parent=self)
            return

        code = generate_code(prefix, year)
        self._last_code   = code
        self._last_school = school
        self._code_var.set(code)
        self._saved_lbl.config(text="")
        self.app.set_status(f"Code generated for {school}")

    def _copy(self):
        code = self._code_var.get()
        if code == "—":
            return
        self.clipboard_clear()
        self.clipboard_append(code)
        self.app.set_status("Code copied to clipboard")

    def _save_to_log(self):
        if not self._last_code or self._code_var.get() == "—":
            messagebox.showinfo("Nothing to Save", "Generate a code first.", parent=self)
            return
        prefix = self._prefix_var.get().strip().upper()
        year   = self._year_var.get().strip()
        _append_log(self._last_school, prefix, year, self._last_code)
        self._saved_lbl.config(text=f"✓  Saved to issued_licenses.json")
        self.app.set_status(f"Saved: {self._last_code}")


# ===========================================================================
# VALIDATE TAB
# ===========================================================================

class ValidateTab(tk.Frame):

    def __init__(self, parent, app: LicenseGeneratorApp):
        super().__init__(parent, bg=BG, padx=40, pady=30)
        self.app = app
        self._build()

    def _build(self):
        _label(self, "Paste Activation Code to Validate")
        self._code_var = tk.StringVar()
        _entry(self, self._code_var, font=("Courier New", 13)).pack(fill="x", ipady=8, pady=(2, 20))

        tk.Button(
            self, text="🔍  Validate Code",
            command=self._validate,
            bg=ACCENT, fg=WHITE,
            font=("Segoe UI", 11, "bold"),
            relief="flat", padx=20, pady=10,
            cursor="hand2", activebackground=ACCENT_DARK, activeforeground=WHITE,
        ).pack(fill="x")

        tk.Frame(self, bg=BG, height=24).pack()

        # Result card
        self._result_card = tk.Frame(self, bg=CARD, padx=24, pady=20)
        self._result_card.pack(fill="x")

        self._result_icon = tk.Label(self._result_card, text="", font=("Segoe UI", 28), bg=CARD)
        self._result_icon.pack(anchor="w")

        self._result_status = tk.Label(self._result_card, text="Enter a code above and click Validate.",
                                       font=FONT_BOLD, bg=CARD, fg=MUTED)
        self._result_status.pack(anchor="w", pady=(4, 4))

        self._result_detail = tk.Label(self._result_card, text="",
                                       font=FONT_BODY, bg=CARD, fg=MUTED, justify="left")
        self._result_detail.pack(anchor="w")

    def _validate(self):
        raw  = self._code_var.get().strip()
        code = raw.upper()

        if not code:
            messagebox.showwarning("Empty", "Please paste a code to validate.", parent=self)
            return

        ok = validate_code(code)

        if ok:
            m      = _CODE_PATTERN.match(code)
            prefix = m.group(1)
            year   = m.group(2)
            self._result_icon.config(text="✅", fg=GREEN)
            self._result_status.config(text="Valid Activation Code", fg=GREEN)
            self._result_detail.config(
                text=f"Prefix: {prefix}    Year: {year}\n"
                     f"This code will be accepted by the application.",
                fg=MUTED,
            )
            self._result_card.config(bg="#0f2a1a")
            self._result_icon.config(bg="#0f2a1a")
            self._result_status.config(bg="#0f2a1a")
            self._result_detail.config(bg="#0f2a1a")
            self.app.set_status(f"✓  Valid: {code}")
        else:
            self._result_icon.config(text="❌", fg=RED)
            self._result_status.config(text="Invalid Activation Code", fg=RED)
            self._result_detail.config(
                text="This code will be rejected by the application.\n"
                     "Check for typos or generate a fresh code.",
                fg=MUTED,
            )
            self._result_card.config(bg="#2a0f0f")
            self._result_icon.config(bg="#2a0f0f")
            self._result_status.config(bg="#2a0f0f")
            self._result_detail.config(bg="#2a0f0f")
            self.app.set_status(f"✗  Invalid: {code}")


# ===========================================================================
# HISTORY TAB
# ===========================================================================

class HistoryTab(tk.Frame):

    def __init__(self, parent, app: LicenseGeneratorApp):
        super().__init__(parent, bg=BG, padx=0, pady=0)
        self.app = app
        self._build()

    def _build(self):
        # Toolbar
        toolbar = tk.Frame(self, bg=BG, padx=24, pady=14)
        toolbar.pack(fill="x")

        tk.Label(toolbar, text="Issued Licenses",
                 font=FONT_TITLE, bg=BG, fg=TEXT).pack(side="left")

        tk.Button(
            toolbar, text="🔄  Refresh",
            command=self.refresh,
            bg=BORDER, fg=TEXT, font=FONT_BOLD,
            relief="flat", padx=12, pady=4,
            cursor="hand2",
        ).pack(side="right")

        tk.Button(
            toolbar, text="🗑️  Clear All",
            command=self._clear,
            bg="#7f1d1d", fg=TEXT, font=FONT_BOLD,
            relief="flat", padx=12, pady=4,
            cursor="hand2",
        ).pack(side="right", padx=(0, 8))

        # Treeview
        cols = ("issued_at", "school_name", "prefix", "year", "code")
        headers = ("Date Issued", "School Name", "Prefix", "Year", "Activation Code")

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Dark.Treeview",
            background=CARD, foreground=TEXT,
            fieldbackground=CARD, rowheight=28,
            font=FONT_BODY,
        )
        style.configure("Dark.Treeview.Heading",
            background=BORDER, foreground=TEXT,
            font=FONT_BOLD, relief="flat",
        )
        style.map("Dark.Treeview",
            background=[("selected", ACCENT_DARK)],
            foreground=[("selected", WHITE)],
        )

        frame = tk.Frame(self, bg=BG)
        frame.pack(fill="both", expand=True, padx=24, pady=(0, 12))

        sb = tk.Scrollbar(frame, bg=BORDER)
        sb.pack(side="right", fill="y")

        self._tree = ttk.Treeview(
            frame, columns=cols, show="headings",
            style="Dark.Treeview", yscrollcommand=sb.set,
        )
        sb.config(command=self._tree.yview)

        widths = [120, 220, 70, 60, 180]
        for col, hdr, w in zip(cols, headers, widths):
            self._tree.heading(col, text=hdr)
            self._tree.column(col, width=w, anchor="w")

        self._tree.pack(fill="both", expand=True)

        # Copy selected code button
        tk.Button(
            self, text="📋  Copy Selected Code",
            command=self._copy_selected,
            bg=BORDER, fg=TEXT, font=FONT_BOLD,
            relief="flat", padx=14, pady=6, cursor="hand2",
        ).pack(anchor="e", padx=24, pady=(0, 16))

    def refresh(self):
        for row in self._tree.get_children():
            self._tree.delete(row)
        records = _load_log()
        for r in reversed(records):  # newest first
            self._tree.insert("", "end", values=(
                r.get("issued_at", ""),
                r.get("school_name", ""),
                r.get("prefix", ""),
                r.get("year", ""),
                r.get("code", ""),
            ))
        self.app.set_status(f"{len(records)} license(s) in log")

    def _copy_selected(self):
        sel = self._tree.selection()
        if not sel:
            messagebox.showinfo("Nothing Selected", "Click a row first.", parent=self)
            return
        values = self._tree.item(sel[0])["values"]
        code = str(values[4]) if len(values) > 4 else ""
        self.clipboard_clear()
        self.clipboard_append(code)
        self.app.set_status(f"Copied: {code}")

    def _clear(self):
        records = _load_log()
        if not records:
            messagebox.showinfo("Empty", "No records to clear.", parent=self)
            return
        if messagebox.askyesno("Clear History",
                f"Delete all {len(records)} records from issued_licenses.json?\n\n"
                "This cannot be undone.", parent=self):
            _save_log([])
            self.refresh()
            self.app.set_status("History cleared")


# ===========================================================================
# SHARED WIDGET HELPERS
# ===========================================================================

def _label(parent, text: str):
    tk.Label(parent, text=text, font=FONT_BOLD, bg=parent.cget("bg"), fg=MUTED).pack(anchor="w")


def _entry(parent, var: tk.StringVar, font=FONT_BODY):
    return tk.Entry(
        parent, textvariable=var,
        font=font,
        bg=CARD, fg=TEXT, insertbackground=TEXT,
        relief="flat", bd=0,
        highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT,
    )


# ===========================================================================
# ENTRY POINT
# ===========================================================================

if __name__ == "__main__":
    app = LicenseGeneratorApp()
    app.mainloop()
