# =============================================================================
# gui.py — Tkinter desktop GUI for School Results Management System
# Licensed To: St. Lawrence Academy
# Developed By: Zacharia Achien Dutic
# Contact: +211928614674
# =============================================================================
# NAVIGATION FIX NOTES:
#   The previous version used pack() for all frames which caused two bugs:
#   1. show_frame() destroyed the current frame while a click event was still
#      propagating through it — Tkinter silently aborted the navigation.
#   2. New frames were packed on top of old ones instead of replacing them.
#
#   FIX: Use the standard Tkinter pattern of raising frames with tkraise().
#   All screens are pre-created and stacked in the same container grid cell.
#   Switching screens simply calls frame.tkraise() — no destroy/recreate,
#   no event propagation issues, instant and reliable.
#   Screens that need fresh data on every visit override refresh() which is
#   called by show_frame() after raising the frame.
# =============================================================================
# PERFORMANCE NOTES (for slow Windows computers):
#   - App uses tkraise() — all frames pre-built at startup, zero recreation cost.
#   - Search uses a 300ms debounce timer so typing doesn't hammer the listbox.
#   - Marks grid uses StringVar only (no per-cell validation on every keystroke).
#   - Report generation runs in a daemon thread — GUI never freezes.
#   - Image cache in reports.py means logo/stamp loaded once for the whole batch.
#   - Style objects in reports.py built once at import, not per PDF.
#   - Processor annual data uses vectorised map() not row-by-row apply().
# =============================================================================

import os
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from datetime import datetime

from config import (
    APP_TITLE, APP_WIDTH, APP_HEIGHT,
    THEME_PRIMARY, THEME_SECONDARY, THEME_ACCENT,
    THEME_BG, THEME_TEXT, THEME_TEXT_DARK,
    CLASSES, TERMS, SCHOOL_NAME, DEVELOPER, CONTACT, LICENSE_TO,
    AUTO_SAVE_INTERVAL,
)
from utils           import ensure_dirs, today_str
from student_manager import student_manager
from subject_manager import subject_manager
from marks_manager   import marks_manager
from processor       import processor
from reports         import (
    report_card_generator,
    generate_merit_list,
    generate_class_statistics,
    generate_ranked_excel,
)
from validators import validate_excel_sheets, validate_info_sheet, validate_results_sheet
from login import show_change_password_dialog
from license_manager import show_license_info
import pandas as pd

# ---------------------------------------------------------------------------
# Shared colour constant
# ---------------------------------------------------------------------------
GREY_TEXT = "#6b7280"


# ===========================================================================
# SHARED WIDGET HELPERS
# ===========================================================================

def make_button(parent, text, command, color=None, **kwargs):
    """Styled button used throughout the application."""
    color = color or THEME_SECONDARY
    btn = tk.Button(
        parent, text=text, command=command,
        bg=color, fg=THEME_TEXT,
        font=("Segoe UI", 10, "bold"),
        relief="flat", padx=12, pady=6,
        cursor="hand2", activebackground=color,
        activeforeground=THEME_TEXT, **kwargs,
    )
    return btn


def make_header(parent, title):
    """Navy header bar with white title text."""
    frame = tk.Frame(parent, bg=THEME_PRIMARY, height=56)
    frame.pack(fill="x", side="top")
    frame.pack_propagate(False)
    tk.Label(
        frame, text=title,
        font=("Segoe UI", 15, "bold"),
        fg=THEME_TEXT, bg=THEME_PRIMARY,
    ).pack(side="left", padx=20, pady=10)
    return frame


def scrolled_listbox(parent, **kwargs):
    """Listbox with vertical scrollbar. Returns (frame, listbox)."""
    frame = tk.Frame(parent, bg=THEME_BG)
    sb = tk.Scrollbar(frame)
    lb = tk.Listbox(
        frame, yscrollcommand=sb.set,
        font=("Segoe UI", 10), selectmode="single", **kwargs,
    )
    sb.config(command=lb.yview)
    sb.pack(side="right", fill="y")
    lb.pack(side="left", fill="both", expand=True)
    return frame, lb


# ===========================================================================
# MAIN APPLICATION WINDOW
# ===========================================================================

class App(tk.Tk):
    """
    Root window.  All screens (frames) are created once at startup and
    stacked in the same grid cell.  show_frame() raises the chosen frame
    to the top and calls its refresh() method for fresh data.
    """

    def __init__(self):
        super().__init__()
        self.title(f"{APP_TITLE} — {SCHOOL_NAME}")
        self.geometry(f"{APP_WIDTH}x{APP_HEIGHT}")
        self.configure(bg=THEME_BG)
        self.resizable(True, True)
        self.minsize(900, 600)

        ensure_dirs()

        # Single container — all frames are placed in row=0, col=0
        self.container = tk.Frame(self, bg=THEME_BG)
        self.container.pack(fill="both", expand=True)
        self.container.grid_rowconfigure(0, weight=1)
        self.container.grid_columnconfigure(0, weight=1)

        # Build every screen once
        self._frames = {}
        for FrameClass in (
            MainMenuFrame,
            StudentManagementFrame,
            SubjectManagementFrame,
            MarksEntryFrame,
            ResultsDashboardFrame,
            ExcelUploadFrame,
            SettingsFrame,
        ):
            frame = FrameClass(self.container, self)
            # Stack all frames at the same grid position
            frame.grid(row=0, column=0, sticky="nsew")
            self._frames[FrameClass.__name__] = frame

        # Show the main menu first
        self.show_frame("MainMenuFrame")

    def show_frame(self, name):
        """
        Raise the named frame to the top and call its refresh() if defined.
        Uses after() so the raise completes before refresh() runs,
        avoiding any event-propagation conflicts.
        """
        frame = self._frames.get(name)
        if frame is None:
            messagebox.showerror("Navigation Error", f"Screen '{name}' not found.")
            return
        frame.tkraise()
        # Schedule refresh after the current event finishes
        if hasattr(frame, "refresh"):
            self.after(10, frame.refresh)


# ===========================================================================
# SCREEN 1 — MAIN MENU
# ===========================================================================

class MainMenuFrame(tk.Frame):
    """Landing screen with clickable navigation cards."""

    def __init__(self, parent, controller):
        super().__init__(parent, bg=THEME_BG)
        self.controller = controller
        self._build()

    def _build(self):
        # Header
        make_header(self, f"🏫  {SCHOOL_NAME}  —  Results Management System")

        # Subtitle bar
        sub = tk.Frame(self, bg=THEME_PRIMARY, height=26)
        sub.pack(fill="x")
        tk.Label(sub,
                 text=f"Licensed to: {LICENSE_TO}  |  Developed by: {DEVELOPER}  |  {CONTACT}",
                 font=("Segoe UI", 8), fg="#aab8c2", bg=THEME_PRIMARY,
                 ).pack(side="left", padx=20)
        tk.Label(sub, text=today_str(),
                 font=("Segoe UI", 8), fg="#aab8c2", bg=THEME_PRIMARY,
                 ).pack(side="right", padx=20)

        # Card grid
        body = tk.Frame(self, bg=THEME_BG)
        body.pack(fill="both", expand=True, padx=40, pady=30)

        menu_items = [
            ("👨‍🎓", "Pupil Management",           "StudentManagementFrame",
             "Add, edit, and delete pupils for each class"),
            ("✏️",  "Marks Entry",                  "MarksEntryFrame",
             "Enter subject marks directly — no Excel needed"),
            ("📊",  "Results Dashboard",            "ResultsDashboardFrame",
             "View class statistics before generating reports"),
            ("📄",  "Generate Reports\n(stored marks)", "_generate_dialog",
             "Generate PDFs and Excel from entered marks"),
            ("📂",  "Upload Excel File",            "ExcelUploadFrame",
             "Import results from a pre-prepared Excel workbook"),
            ("🔧",  "Subject Management",           "SubjectManagementFrame",
             "Add, edit, or remove exam subjects"),
            ("ℹ️",  "About / Settings",             "SettingsFrame",
             "App information and developer contact"),
        ]

        cols = 3
        for i, (icon, label, target, desc) in enumerate(menu_items):
            row = i // cols
            col = i % cols
            self._make_card(body, icon, label, desc, target, row, col)
            body.columnconfigure(col, weight=1)
            body.rowconfigure(row, weight=1)

    def _make_card(self, parent, icon, label, desc, target, row, col):
        """Build one clickable card and bind ALL its widgets to navigate."""

        # 1. Create the card frame
        card = tk.Frame(
            parent, bg="white",
            highlightbackground="#d0d7de", highlightthickness=1,
            cursor="hand2",
        )
        card.grid(row=row, column=col, padx=12, pady=12, sticky="nsew")

        # 2. Add child widgets
        lbl_icon  = tk.Label(card, text=icon,  font=("Segoe UI", 28), bg="white", cursor="hand2")
        lbl_title = tk.Label(card, text=label, font=("Segoe UI", 11, "bold"),
                             bg="white", fg=THEME_TEXT_DARK, wraplength=200, cursor="hand2")
        lbl_desc  = tk.Label(card, text=desc,  font=("Segoe UI", 9),
                             bg="white", fg=GREY_TEXT, wraplength=200, cursor="hand2")
        lbl_icon.pack(pady=(18, 4))
        lbl_title.pack()
        lbl_desc.pack(pady=(4, 18))

        # 3. Click handler — use after() so the click event fully completes
        #    before we switch frames (prevents Tkinter destroy-during-event crash)
        def on_click(event=None, t=target):
            if t == "_generate_dialog":
                self.after(50, self._open_generate_dialog)
            else:
                self.after(50, lambda: self.controller.show_frame(t))

        # 4. Bind every widget in the card
        for w in (card, lbl_icon, lbl_title, lbl_desc):
            w.bind("<Button-1>", on_click)

        # 5. Hover effect
        def enter(e):
            card.configure(highlightbackground=THEME_SECONDARY, highlightthickness=2)
        def leave(e):
            card.configure(highlightbackground="#d0d7de", highlightthickness=1)
        for w in (card, lbl_icon, lbl_title, lbl_desc):
            w.bind("<Enter>", enter)
            w.bind("<Leave>", leave)

    def _open_generate_dialog(self):
        """Toplevel dialog: pick class/term/year then generate reports."""
        dlg = tk.Toplevel(self)
        dlg.title("Generate Reports")
        dlg.geometry("380x290")
        dlg.resizable(False, False)
        dlg.grab_set()
        dlg.configure(bg=THEME_BG)
        dlg.transient(self.controller)

        tk.Label(dlg, text="Generate Reports From Stored Marks",
                 font=("Segoe UI", 12, "bold"), bg=THEME_BG, fg=THEME_PRIMARY,
                 ).pack(pady=16)

        form = tk.Frame(dlg, bg=THEME_BG)
        form.pack(padx=20, fill="x")

        fields = {}
        for lbl, opts, default in [
            ("Class", CLASSES,                              "Primary 4"),
            ("Term",  TERMS,                               "Term 1"),
            ("Year",  [str(y) for y in range(2020, 2036)], str(datetime.now().year)),
        ]:
            row = tk.Frame(form, bg=THEME_BG)
            row.pack(fill="x", pady=5)
            tk.Label(row, text=lbl, width=8, anchor="w",
                     font=("Segoe UI", 10), bg=THEME_BG).pack(side="left")
            var = tk.StringVar(value=default)
            ttk.Combobox(row, textvariable=var, values=opts,
                         state="readonly", width=22).pack(side="left", padx=6)
            fields[lbl] = var

        def go():
            c = fields["Class"].get()
            t = fields["Term"].get()
            y = fields["Year"].get()
            dlg.destroy()
            GenerateReportsDialog(self.controller, c, t, y)

        make_button(dlg, "⚡  Generate Reports", go, THEME_SECONDARY).pack(pady=18)


# ===========================================================================
# SCREEN 2 — STUDENT MANAGEMENT
# ===========================================================================

class StudentManagementFrame(tk.Frame):

    def __init__(self, parent, controller):
        super().__init__(parent, bg=THEME_BG)
        self.controller = controller
        self._build()

    def _build(self):
        make_header(self, "👨‍🎓  Pupil Management")

        # Back button bar
        bar = tk.Frame(self, bg=THEME_BG)
        bar.pack(fill="x", padx=10, pady=6)
        make_button(bar, "← Main Menu",
                    lambda: self.controller.show_frame("MainMenuFrame"),
                    THEME_PRIMARY).pack(side="left")

        # Class selector
        sel = tk.Frame(self, bg=THEME_BG)
        sel.pack(fill="x", padx=20, pady=4)
        tk.Label(sel, text="Class:", font=("Segoe UI", 11), bg=THEME_BG).pack(side="left")
        self.class_var = tk.StringVar(value=CLASSES[0])
        cb = ttk.Combobox(sel, textvariable=self.class_var,
                          values=CLASSES, state="readonly", width=20)
        cb.pack(side="left", padx=8)
        cb.bind("<<ComboboxSelected>>", lambda e: self._refresh_list())

        # Search bar
        search_bar = tk.Frame(self, bg=THEME_BG)
        search_bar.pack(fill="x", padx=20, pady=2)
        tk.Label(search_bar, text="🔍 Search:", font=("Segoe UI", 10), bg=THEME_BG).pack(side="left")
        self.search_var   = tk.StringVar()
        self._search_after = None   # debounce timer ID

        def _debounced_search(*_):
            # Cancel any pending search and wait 300ms before running.
            # This prevents hammering the listbox on every keystroke on slow PCs.
            if self._search_after:
                self.after_cancel(self._search_after)
            self._search_after = self.after(300, self._refresh_list)

        self.search_var.trace("w", _debounced_search)
        tk.Entry(search_bar, textvariable=self.search_var,
                 font=("Segoe UI", 10), width=30).pack(side="left", padx=6)

        # Main body
        body = tk.Frame(self, bg=THEME_BG)
        body.pack(fill="both", expand=True, padx=20, pady=4)
        body.columnconfigure(0, weight=1)

        list_frame, self.listbox = scrolled_listbox(body, width=50, height=22)
        list_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 10))

        # Controls
        ctrl = tk.Frame(body, bg=THEME_BG)
        ctrl.grid(row=0, column=1, sticky="n", pady=4)

        tk.Label(ctrl, text="Pupil Name:", font=("Segoe UI", 10), bg=THEME_BG).pack(anchor="w")
        self.name_var = tk.StringVar()
        tk.Entry(ctrl, textvariable=self.name_var,
                 font=("Segoe UI", 10), width=28).pack(pady=(2, 10))

        make_button(ctrl, "➕  Add Pupil",     self._add,    THEME_SECONDARY).pack(fill="x", pady=3)
        make_button(ctrl, "✏️  Edit Selected",    self._edit,   THEME_PRIMARY).pack(fill="x", pady=3)
        make_button(ctrl, "🗑️  Delete Selected",  self._delete, THEME_ACCENT).pack(fill="x", pady=3)

        self.count_label = tk.Label(ctrl, text="", font=("Segoe UI", 9),
                                    bg=THEME_BG, fg=GREY_TEXT)
        self.count_label.pack(pady=8)

    def refresh(self):
        self._refresh_list()

    def _refresh_list(self):
        self.listbox.delete(0, "end")
        names  = student_manager.get_students(self.class_var.get())
        search = self.search_var.get().strip().lower()
        shown  = [n for n in names if search in n.lower()] if search else names
        for name in shown:
            self.listbox.insert("end", name)
        self.count_label.config(text=f"Total: {len(names)} pupils")

    def _add(self):
        error = student_manager.add_student(self.class_var.get(), self.name_var.get().strip())
        if error:
            messagebox.showerror("Error", error)
        else:
            self.name_var.set("")
            self._refresh_list()

    def _edit(self):
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showwarning("No Selection", "Select a student to edit.")
            return
        old  = self.listbox.get(sel[0])
        new  = self.name_var.get().strip()
        if not new:
            messagebox.showwarning("Input Required", "Enter the new name above.")
            return
        error = student_manager.edit_student(self.class_var.get(), old, new)
        if error:
            messagebox.showerror("Error", error)
        else:
            self.name_var.set("")
            self._refresh_list()

    def _delete(self):
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showwarning("No Selection", "Select a student to delete.")
            return
        name = self.listbox.get(sel[0])
        if messagebox.askyesno("Confirm Delete",
                               f"Delete '{name}' from {self.class_var.get()}?\nThis cannot be undone."):
            error = student_manager.delete_student(self.class_var.get(), name)
            if error:
                messagebox.showerror("Error", error)
            else:
                self._refresh_list()


# ===========================================================================
# SCREEN 3 — SUBJECT MANAGEMENT
# ===========================================================================

class SubjectManagementFrame(tk.Frame):

    def __init__(self, parent, controller):
        super().__init__(parent, bg=THEME_BG)
        self.controller = controller
        self._build()

    def _build(self):
        make_header(self, "🔧  Subject Management")

        bar = tk.Frame(self, bg=THEME_BG)
        bar.pack(fill="x", padx=10, pady=6)
        make_button(bar, "← Main Menu",
                    lambda: self.controller.show_frame("MainMenuFrame"),
                    THEME_PRIMARY).pack(side="left")

        body = tk.Frame(self, bg=THEME_BG)
        body.pack(fill="both", expand=True, padx=40, pady=20)
        body.columnconfigure(0, weight=1)

        list_frame, self.listbox = scrolled_listbox(body, width=45, height=22)
        list_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 20))

        ctrl = tk.Frame(body, bg=THEME_BG)
        ctrl.grid(row=0, column=1, sticky="n")

        tk.Label(ctrl, text="Subject Name:", font=("Segoe UI", 10), bg=THEME_BG).pack(anchor="w")
        self.subject_var = tk.StringVar()
        tk.Entry(ctrl, textvariable=self.subject_var,
                 font=("Segoe UI", 10), width=28).pack(pady=(2, 10))

        make_button(ctrl, "➕  Add Subject",      self._add,    THEME_SECONDARY).pack(fill="x", pady=3)
        make_button(ctrl, "✏️  Rename Selected",   self._edit,   THEME_PRIMARY).pack(fill="x", pady=3)
        make_button(ctrl, "🗑️  Remove Selected",   self._delete, THEME_ACCENT).pack(fill="x", pady=3)
        tk.Frame(ctrl, bg=THEME_BG, height=16).pack()
        make_button(ctrl, "↺  Reset to Defaults", self._reset,  "#6b7280").pack(fill="x", pady=3)

    def refresh(self):
        self._refresh_list()

    def _refresh_list(self):
        self.listbox.delete(0, "end")
        for s in subject_manager.get_subjects():
            self.listbox.insert("end", s)

    def _add(self):
        err = subject_manager.add_subject(self.subject_var.get())
        if err:
            messagebox.showerror("Error", err)
        else:
            self.subject_var.set("")
            self._refresh_list()

    def _edit(self):
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showwarning("No Selection", "Select a subject to rename.")
            return
        old = self.listbox.get(sel[0])
        new = self.subject_var.get().strip()
        if not new:
            messagebox.showwarning("Input Required", "Enter the new name above.")
            return
        err = subject_manager.edit_subject(old, new)
        if err:
            messagebox.showerror("Error", err)
        else:
            self.subject_var.set("")
            self._refresh_list()

    def _delete(self):
        sel = self.listbox.curselection()
        if not sel:
            messagebox.showwarning("No Selection", "Select a subject to remove.")
            return
        name = self.listbox.get(sel[0])
        if messagebox.askyesno("Confirm", f"Remove subject '{name}'?"):
            err = subject_manager.remove_subject(name)
            if err:
                messagebox.showerror("Error", err)
            else:
                self._refresh_list()

    def _reset(self):
        if messagebox.askyesno("Reset", "Reset to the default subject list?"):
            subject_manager.reset_to_defaults()
            self._refresh_list()


# ===========================================================================
# SCREEN 4 — MARKS ENTRY (spreadsheet-style grid)
# ===========================================================================

class MarksEntryFrame(tk.Frame):

    def __init__(self, parent, controller):
        super().__init__(parent, bg=THEME_BG)
        self.controller = controller
        self._autosave_id = None
        self._marks_data   = {}
        self._students     = []
        self._subjects     = []
        self._entry_refs   = {}   # (row, col) -> Entry widget
        self._build_chrome()
        self._build_grid_area()
        self._schedule_autosave()

    # -- Static UI (header, selectors, save button) -------------------------
    def _build_chrome(self):
        make_header(self, "✏️  Marks Entry")

        bar = tk.Frame(self, bg=THEME_BG)
        bar.pack(fill="x", padx=10, pady=6)
        make_button(bar, "← Main Menu",
                    lambda: self.controller.show_frame("MainMenuFrame"),
                    THEME_PRIMARY).pack(side="left", padx=(0, 8))
        make_button(bar, "💾  Save Now", self._save_all, THEME_SECONDARY).pack(side="left")
        self.status_lbl = tk.Label(bar, text="", font=("Segoe UI", 9),
                                   fg=GREY_TEXT, bg=THEME_BG)
        self.status_lbl.pack(side="left", padx=16)

        sel = tk.Frame(self, bg=THEME_BG)
        sel.pack(fill="x", padx=20, pady=4)

        self.class_var = tk.StringVar(value=CLASSES[0])
        self.term_var  = tk.StringVar(value=TERMS[0])
        self.year_var  = tk.StringVar(value=str(datetime.now().year))

        for lbl, var, opts in [
            ("Class:", self.class_var, CLASSES),
            ("Term:",  self.term_var,  TERMS),
            ("Year:",  self.year_var,  [str(y) for y in range(2020, 2036)]),
        ]:
            tk.Label(sel, text=lbl, font=("Segoe UI", 10), bg=THEME_BG).pack(side="left", padx=(8, 2))
            ttk.Combobox(sel, textvariable=var, values=opts,
                         state="readonly", width=16).pack(side="left", padx=(0, 10))

        make_button(sel, "▶  Load Grid", self._load_grid, THEME_PRIMARY).pack(side="left")

    def _build_grid_area(self):
        """Scrollable area that holds the marks entry table."""
        self.grid_outer = tk.Frame(self, bg=THEME_BG)
        self.grid_outer.pack(fill="both", expand=True, padx=10, pady=4)

    # -- Called when the user clicks Load Grid or navigates here ------------
    def refresh(self):
        # Do NOT auto-reload on every navigation — teacher might lose work.
        # They click "Load Grid" explicitly.
        pass

    def _load_grid(self):
        """Build the entry table for the chosen class/term/year."""
        # Clear previous grid
        for w in self.grid_outer.winfo_children():
            w.destroy()
        self._entry_refs = {}
        self._marks_data  = {}

        class_   = self.class_var.get()
        term     = self.term_var.get()
        year     = self.year_var.get()
        subjects = subject_manager.get_subjects()
        students = student_manager.get_students(class_)

        self._students = students
        self._subjects = subjects

        if not students:
            tk.Label(self.grid_outer,
                     text=f"No pupils found in {class_}.\n"
                          "Go to Pupil Management to add pupils first.",
                     font=("Segoe UI", 12), bg=THEME_BG, fg=THEME_ACCENT,
                     ).pack(pady=60)
            return

        # Load saved marks
        for subject in subjects:
            saved = marks_manager.load_marks(subject, year, term, class_)
            for name, mark in saved.items():
                self._marks_data.setdefault(name, {})[subject] = (
                    "" if mark is None else str(int(mark) if float(mark) == int(float(mark)) else mark)
                )
        for name in students:
            self._marks_data.setdefault(name, {})
            for sub in subjects:
                self._marks_data[name].setdefault(sub, "")

        # --- Scrollable canvas ---
        canvas = tk.Canvas(self.grid_outer, bg=THEME_BG, highlightthickness=0)
        vsb    = ttk.Scrollbar(self.grid_outer, orient="vertical",   command=canvas.yview)
        hsb    = ttk.Scrollbar(self.grid_outer, orient="horizontal", command=canvas.xview)
        canvas.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        hsb.pack(side="bottom", fill="x")
        vsb.pack(side="right",  fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        table = tk.Frame(canvas, bg="white")
        win_id = canvas.create_window((0, 0), window=table, anchor="nw")
        table.bind("<Configure>", lambda e: canvas.configure(
            scrollregion=canvas.bbox("all")))

        # Mouse-wheel scrolling
        def _on_mousewheel(e):
            canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        # --- Header row ---
        headers    = ["#", "Pupil Name"] + subjects
        col_widths = [3,   22]              + [10] * len(subjects)

        for c, (h, w) in enumerate(zip(headers, col_widths)):
            tk.Label(table, text=h, width=w,
                     font=("Segoe UI", 10, "bold"),
                     bg=THEME_PRIMARY, fg=THEME_TEXT,
                     padx=4, pady=4, relief="flat",
                     ).grid(row=0, column=c, sticky="nsew", padx=1, pady=1)

        # --- Data rows ---
        for r, name in enumerate(students, start=1):
            row_bg = "white" if r % 2 == 0 else "#f8fafc"

            tk.Label(table, text=str(r), bg=row_bg,
                     font=("Segoe UI", 9), width=3, pady=3,
                     ).grid(row=r, column=0, sticky="nsew", padx=1)

            tk.Label(table, text=name, bg=row_bg,
                     font=("Segoe UI", 10), anchor="w", padx=6, width=22,
                     ).grid(row=r, column=1, sticky="nsew", padx=1)

            for s, subject in enumerate(subjects):
                col_idx = s + 2
                var = tk.StringVar(value=self._marks_data[name].get(subject, ""))
                entry = tk.Entry(table, textvariable=var,
                                 font=("Segoe UI", 10), width=8,
                                 justify="center", bg=row_bg, relief="flat", bd=1)
                entry.grid(row=r, column=col_idx, sticky="nsew", padx=1, pady=1)
                self._entry_refs[(r, col_idx)] = (entry, var, name, subject)

                entry.bind("<FocusOut>", lambda e, n=name, sb=subject, v=var:
                           self._on_change(n, sb, v))
                entry.bind("<Tab>",    lambda e, rr=r, cc=col_idx: self._tab(rr, cc))
                entry.bind("<Return>", lambda e, rr=r, cc=col_idx: self._enter(rr, cc, len(students)))

        self.status_lbl.config(
            text=f"Loaded {len(students)} pupils × {len(subjects)} subjects")

    def _on_change(self, name, subject, var):
        from validators import validate_single_mark
        val = var.get().strip()
        err = validate_single_mark(val)
        if err and val != "":
            messagebox.showwarning("Invalid Mark",
                                   f"Pupil: {name}  |  Subject: {subject}\n{err}")
            var.set("")
        else:
            self._marks_data.setdefault(name, {})[subject] = val

    def _tab(self, row, col):
        total_cols = 2 + len(self._subjects)
        nc, nr = col + 1, row
        if nc >= total_cols:
            nc = 2; nr += 1
        ref = self._entry_refs.get((nr, nc))
        if ref:
            ref[0].focus_set()

    def _enter(self, row, col, total_rows):
        nr = row + 1 if row < total_rows else 1
        ref = self._entry_refs.get((nr, col))
        if ref:
            ref[0].focus_set()

    def _save_all(self):
        class_ = self.class_var.get()
        term   = self.term_var.get()
        year   = self.year_var.get()
        for subject in self._subjects:
            to_save = {}
            for name in self._students:
                val = self._marks_data.get(name, {}).get(subject, "")
                try:
                    to_save[name] = float(val) if str(val).strip() else None
                except ValueError:
                    to_save[name] = None
            marks_manager.save_marks(to_save, subject, year, term, class_)
        self.status_lbl.config(
            text=f"Saved at {datetime.now().strftime('%H:%M:%S')}")

    def _schedule_autosave(self):
        self._autosave_id = self.after(AUTO_SAVE_INTERVAL * 1000, self._autosave)

    def _autosave(self):
        if self._students:
            self._save_all()
        self._schedule_autosave()

    def destroy(self):
        if self._autosave_id:
            self.after_cancel(self._autosave_id)
        super().destroy()


# ===========================================================================
# SCREEN 5 — RESULTS DASHBOARD
# ===========================================================================

class ResultsDashboardFrame(tk.Frame):

    def __init__(self, parent, controller):
        super().__init__(parent, bg=THEME_BG)
        self.controller = controller
        self._build()

    def _build(self):
        make_header(self, "📊  Results Dashboard")

        bar = tk.Frame(self, bg=THEME_BG)
        bar.pack(fill="x", padx=10, pady=6)
        make_button(bar, "← Main Menu",
                    lambda: self.controller.show_frame("MainMenuFrame"),
                    THEME_PRIMARY).pack(side="left")

        sel = tk.Frame(self, bg=THEME_BG)
        sel.pack(fill="x", padx=20, pady=8)

        self.class_var = tk.StringVar(value=CLASSES[0])
        self.term_var  = tk.StringVar(value=TERMS[0])
        self.year_var  = tk.StringVar(value=str(datetime.now().year))

        for lbl, var, opts in [
            ("Class:", self.class_var, CLASSES),
            ("Term:",  self.term_var,  TERMS),
            ("Year:",  self.year_var,  [str(y) for y in range(2020, 2036)]),
        ]:
            tk.Label(sel, text=lbl, font=("Segoe UI", 10), bg=THEME_BG).pack(side="left", padx=(8, 2))
            ttk.Combobox(sel, textvariable=var, values=opts,
                         state="readonly", width=16).pack(side="left", padx=(0, 10))

        make_button(sel, "▶  Load Stats", self._load_stats, THEME_PRIMARY).pack(side="left")

        self.stats_area = tk.Frame(self, bg=THEME_BG)
        self.stats_area.pack(fill="both", expand=True, padx=40, pady=10)

    def refresh(self):
        pass  # User presses Load Stats explicitly

    def _load_stats(self):
        for w in self.stats_area.winfo_children():
            w.destroy()

        class_ = self.class_var.get()
        term   = self.term_var.get()
        year   = self.year_var.get()
        stats  = marks_manager.get_dashboard_stats(year, term, class_)

        tk.Label(self.stats_area,
                 text=f"{class_}  —  {term}  {year}",
                 font=("Segoe UI", 14, "bold"),
                 bg=THEME_BG, fg=THEME_PRIMARY).pack(pady=(0, 20))

        items = [
            ("👨‍🎓 Total Pupils",  str(stats["students"])),
            ("📚 Subjects Entered", str(stats["subjects"])),
            ("📈 Class Average",    f"{stats['class_avg']:.2f}"  if stats["class_avg"] else "—"),
            ("🏆 Highest Average",  f"{stats['highest']:.2f}"    if stats["highest"]   else "—"),
            ("📉 Lowest Average",   f"{stats['lowest']:.2f}"     if stats["lowest"]    else "—"),
            ("🥇 Top Pupil",      stats["top_student"]),
            ("🔻 Bottom Pupil",   stats["bottom_student"]),
        ]

        grid = tk.Frame(self.stats_area, bg=THEME_BG)
        grid.pack()
        for i, (label, value) in enumerate(items):
            card = tk.Frame(grid, bg="white", padx=20, pady=14,
                            highlightbackground="#d0d7de", highlightthickness=1)
            card.grid(row=i // 3, column=i % 3, padx=12, pady=10, sticky="ew")
            tk.Label(card, text=label, font=("Segoe UI", 9),
                     fg=GREY_TEXT, bg="white").pack()
            tk.Label(card, text=value, font=("Segoe UI", 16, "bold"),
                     fg=THEME_PRIMARY, bg="white").pack()


# ===========================================================================
# SCREEN 6 — EXCEL UPLOAD
# ===========================================================================

class ExcelUploadFrame(tk.Frame):

    def __init__(self, parent, controller):
        super().__init__(parent, bg=THEME_BG)
        self.controller    = controller
        self.selected_file = tk.StringVar()
        self._build()

    def _build(self):
        make_header(self, "📂  Upload Excel Results File")

        bar = tk.Frame(self, bg=THEME_BG)
        bar.pack(fill="x", padx=10, pady=6)
        make_button(bar, "← Main Menu",
                    lambda: self.controller.show_frame("MainMenuFrame"),
                    THEME_PRIMARY).pack(side="left")

        body = tk.Frame(self, bg=THEME_BG)
        body.pack(fill="both", expand=True, padx=60, pady=20)

        # Class selector
        r1 = tk.Frame(body, bg=THEME_BG)
        r1.pack(fill="x", pady=8)
        tk.Label(r1, text="Select Class:", font=("Segoe UI", 11), bg=THEME_BG).pack(side="left")
        self.class_var = tk.StringVar(value=CLASSES[0])
        ttk.Combobox(r1, textvariable=self.class_var,
                     values=CLASSES, state="readonly", width=24).pack(side="left", padx=10)

        # File picker
        r2 = tk.Frame(body, bg=THEME_BG)
        r2.pack(fill="x", pady=8)
        make_button(r2, "📁  Browse Excel File", self._browse, THEME_PRIMARY).pack(side="left")
        tk.Label(r2, textvariable=self.selected_file,
                 font=("Segoe UI", 9), fg=GREY_TEXT, bg=THEME_BG,
                 wraplength=500).pack(side="left", padx=12)

        # Info box
        info = tk.Frame(body, bg="#e8f4fd", padx=16, pady=12,
                        highlightbackground="#90cdf4", highlightthickness=1)
        info.pack(fill="x", pady=12)
        tk.Label(info, text="📋  Expected Excel Structure:",
                 font=("Segoe UI", 10, "bold"), bg="#e8f4fd").pack(anchor="w")
        tk.Label(info,
                 text="Sheet 1 (Info):    Fields → School, Class, Term, Year\n"
                      "Sheet 2 (Results): Columns → Student Name, [Subject1], [Subject2], …\n"
                      "All mark cells must contain numbers between 0 and 100.",
                 font=("Segoe UI", 9), bg="#e8f4fd", justify="left").pack(anchor="w", pady=4)

        # Progress and status
        self.progress  = ttk.Progressbar(body, mode="indeterminate", length=400)
        self.status_lb = tk.Label(body, text="", font=("Segoe UI", 10),
                                  bg=THEME_BG, fg=GREY_TEXT)
        self.progress.pack(pady=8)
        self.status_lb.pack()

        make_button(body, "⚡  Validate & Generate All Reports",
                    self._generate, THEME_SECONDARY).pack(pady=16)

    def _browse(self):
        path = filedialog.askopenfilename(
            title="Select Results Excel File",
            filetypes=[("Excel Files", "*.xlsx *.xls"), ("All Files", "*.*")],
        )
        if path:
            self.selected_file.set(path)

    def _generate(self):
        path = self.selected_file.get().strip()
        if not path:
            messagebox.showwarning("No File", "Please browse and select an Excel file first.")
            return
        class_ = self.class_var.get()
        self.progress.start(10)
        self.status_lb.config(text="Validating…")
        self.update()

        def worker():
            try:
                err = validate_excel_sheets(path)
                if err:
                    self.after(0, lambda: self._error(err)); return

                info_df    = pd.read_excel(path, sheet_name="Info",    header=None)
                results_df = pd.read_excel(path, sheet_name="Results")

                err = validate_info_sheet(info_df, class_)
                if err:
                    self.after(0, lambda: self._error(err)); return

                err = validate_results_sheet(results_df)
                if err:
                    self.after(0, lambda: self._error(err)); return

                self.after(0, lambda: self.status_lb.config(text="Processing marks…"))
                df_ranked, metadata = processor.process_from_excel(path, class_)
                subjects = metadata["subjects"]
                df_ranked["_total_students"] = len(df_ranked)

                self.after(0, lambda: self.status_lb.config(text="Generating report cards…"))
                report_card_generator.generate_all(
                    df_ranked, metadata, subjects,
                    progress_callback=lambda i, t: self.after(
                        0, lambda i=i, t=t: self.status_lb.config(text=f"Report card {i}/{t}…")),
                )
                self.after(0, lambda: self.status_lb.config(text="Merit list…"))
                generate_merit_list(df_ranked, metadata)
                self.after(0, lambda: self.status_lb.config(text="Statistics…"))
                generate_class_statistics(df_ranked, metadata)
                self.after(0, lambda: self.status_lb.config(text="Excel export…"))
                generate_ranked_excel(df_ranked, metadata)
                self.after(0, self._success)
            except Exception as exc:
                import traceback
                self.after(0, lambda: self._error(f"{exc}\n\n{traceback.format_exc()}"))

        threading.Thread(target=worker, daemon=True).start()

    def _success(self):
        self.progress.stop()
        self.status_lb.config(text="✅  All reports generated!")
        from config import OUTPUT_DIR, REPORT_CARDS_DIR
        messagebox.showinfo("Done!",
                            f"Reports generated successfully.\n\n"
                            f"📁 Report Cards: {REPORT_CARDS_DIR}\n"
                            f"📁 Other files:  {OUTPUT_DIR}")

    def _error(self, msg):
        self.progress.stop()
        self.status_lb.config(text="❌  Error occurred.")
        messagebox.showerror("Error", msg)


# ===========================================================================
# SCREEN 7 — SETTINGS / ABOUT
# ===========================================================================

class SettingsFrame(tk.Frame):

    def __init__(self, parent, controller):
        super().__init__(parent, bg=THEME_BG)
        self.controller = controller
        self._build()

    def _build(self):
        make_header(self, "ℹ️  About & Settings")

        bar = tk.Frame(self, bg=THEME_BG)
        bar.pack(fill="x", padx=10, pady=6)
        make_button(bar, "← Main Menu",
                    lambda: self.controller.show_frame("MainMenuFrame"),
                    THEME_PRIMARY).pack(side="left")

        body = tk.Frame(self, bg="white", padx=40, pady=30)
        body.pack(fill="both", expand=True, padx=40, pady=20)

        rows = [
            ("Application",    APP_TITLE),
            ("Version",        "2.0.0"),
            ("Licensed To",    LICENSE_TO),
            ("Developed By",   DEVELOPER),
            ("Contact",        CONTACT),
            ("School",         SCHOOL_NAME),
            ("",               ""),
            ("Output Folder",  "output/"),
            ("Data Folder",    "data/"),
            ("Assets Folder",  "assets/"),
        ]
        for label, value in rows:
            if not label:
                tk.Frame(body, bg="white", height=10).pack()
                continue
            row = tk.Frame(body, bg="white")
            row.pack(fill="x", pady=3)
            tk.Label(row, text=f"{label}:", width=16, anchor="w",
                     font=("Segoe UI", 10, "bold"), bg="white",
                     fg=THEME_PRIMARY).pack(side="left")
            tk.Label(row, text=value, anchor="w",
                     font=("Segoe UI", 10), bg="white",
                     fg=THEME_TEXT_DARK).pack(side="left")

        tk.Frame(body, bg="white", height=20).pack()

        # ---- Change Password button ----------------------------------------
        tk.Button(
            body,
            text="🔒  Change Administrator Password",
            command=lambda: show_change_password_dialog(self.winfo_toplevel()),
            bg=THEME_PRIMARY,
            fg=THEME_TEXT,
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=14,
            pady=8,
            cursor="hand2",
            activebackground=THEME_PRIMARY,
            activeforeground=THEME_TEXT,
        ).pack(pady=(0, 10))

        # ---- License Information button ------------------------------------
        tk.Button(
            body,
            text="🪦  License Information",
            command=lambda: show_license_info(self.winfo_toplevel()),
            bg=THEME_SECONDARY,
            fg=THEME_TEXT,
            font=("Segoe UI", 10, "bold"),
            relief="flat",
            padx=14,
            pady=8,
            cursor="hand2",
            activebackground=THEME_SECONDARY,
            activeforeground=THEME_TEXT,
        ).pack(pady=(0, 16))

        tk.Frame(body, bg="white", height=4).pack()
        tk.Label(body,
                 text="© 2026 St. Lawrence Academy. All rights reserved.",
                 font=("Segoe UI", 8), fg=GREY_TEXT, bg="white").pack()


# ===========================================================================
# GENERATE REPORTS DIALOG (Toplevel, not a Frame screen)
# ===========================================================================

class GenerateReportsDialog:
    """Progress window for generating reports from stored marks."""

    def __init__(self, controller, class_, term, year):
        self.controller = controller
        win = tk.Toplevel(controller)
        win.title("Generating Reports…")
        win.geometry("460x300")
        win.resizable(False, False)
        win.grab_set()
        win.configure(bg=THEME_BG)
        win.transient(controller)
        self.win = win

        tk.Label(win,
                 text=f"Generating: {class_}  /  {term}  /  {year}",
                 font=("Segoe UI", 12, "bold"),
                 bg=THEME_BG, fg=THEME_PRIMARY).pack(pady=20)

        self.bar = ttk.Progressbar(win, mode="indeterminate", length=380)
        self.bar.pack(pady=8)
        self.lbl = tk.Label(win, text="Starting…",
                            font=("Segoe UI", 10), bg=THEME_BG, fg=GREY_TEXT,
                            wraplength=420)
        self.lbl.pack(pady=4)
        self.bar.start(10)

        threading.Thread(target=self._run,
                         args=(class_, term, year), daemon=True).start()

    def _run(self, class_, term, year):
        try:
            self._st("Processing marks…")
            df, meta, warnings = processor.process_from_stored(year, term, class_)
            df["_total_students"] = len(df)
            subjects = meta["subjects"]

            if warnings:
                msg = "\n".join(warnings)
                self.win.after(0, lambda: messagebox.showwarning("Warnings", msg))

            self._st("Generating report cards…")
            report_card_generator.generate_all(
                df, meta, subjects,
                progress_callback=lambda i, t: self._st(f"Report card {i}/{t}…"),
            )
            self._st("Merit list…")
            generate_merit_list(df, meta)
            self._st("Statistics…")
            generate_class_statistics(df, meta)
            self._st("Ranked Excel…")
            generate_ranked_excel(df, meta)
            self.win.after(0, self._done)
        except Exception as exc:
            import traceback
            msg = f"{exc}\n\n{traceback.format_exc()}"
            self.win.after(0, lambda: self._fail(msg))

    def _st(self, msg):
        self.win.after(0, lambda: self.lbl.config(text=msg))

    def _done(self):
        self.bar.stop()
        self.lbl.config(text="✅  All reports generated!")
        from config import OUTPUT_DIR, REPORT_CARDS_DIR
        messagebox.showinfo("Done!",
                            f"Reports generated.\n\n"
                            f"📁 Report Cards: {REPORT_CARDS_DIR}\n"
                            f"📁 Other files:  {OUTPUT_DIR}")
        self.win.destroy()

    def _fail(self, msg):
        self.bar.stop()
        messagebox.showerror("Error", msg)
        self.win.destroy()
