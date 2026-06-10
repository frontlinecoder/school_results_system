# =============================================================================
# login.py — Administrator Login System
# Licensed To: St. Lawrence Academy
# Developed By: Zacharia Achien Dutic
# Contact: +211928614674
# =============================================================================
# PURPOSE:
#   Provides a secure, professional login window that must be passed before
#   the main dashboard is accessible.  Password is stored as a SHA-256 hash
#   in data/admin.json.  On first run the default password is "Admin123".
#
#   Public API used by main.py:
#       show_login()  →  returns True if login succeeded, False if user exited.
#
#   Public API used by gui.py (SettingsFrame):
#       show_change_password_dialog(parent_window)
# =============================================================================

import os
import json
import hashlib
import tkinter as tk
from tkinter import messagebox

# ---------------------------------------------------------------------------
# Import project constants (colours, paths, school name, app title)
# ---------------------------------------------------------------------------
from config import (
    DATA_DIR,
    SCHOOL_NAME,
    APP_TITLE,
    THEME_PRIMARY,
    THEME_SECONDARY,
    THEME_ACCENT,
    THEME_BG,
    THEME_TEXT,
    THEME_TEXT_DARK,
)

# ---------------------------------------------------------------------------
# Path to the file that stores the administrator password hash
# ---------------------------------------------------------------------------
ADMIN_JSON_PATH = os.path.join(DATA_DIR, "admin.json")

# ---------------------------------------------------------------------------
# Default password used on first run (before the admin changes it)
# ---------------------------------------------------------------------------
DEFAULT_PASSWORD = "Admin123"

# ---------------------------------------------------------------------------
# Minimum length enforced when the admin sets a new password
# ---------------------------------------------------------------------------
MIN_PASSWORD_LENGTH = 8


# ===========================================================================
# PASSWORD HASHING HELPERS
# ===========================================================================

def _hash_password(plain_text: str) -> str:
    """
    Return the SHA-256 hex-digest of *plain_text*.
    This is a one-way transformation — the original password is never stored.
    """
    return hashlib.sha256(plain_text.encode("utf-8")).hexdigest()


def _load_stored_hash() -> str:
    """
    Read the password hash from data/admin.json.
    If the file does not exist yet, create it with the default password hash
    so the application always has a valid credential on first launch.
    Returns the stored hex-digest string.
    """
    # --- First run: admin.json does not exist yet ---
    if not os.path.exists(ADMIN_JSON_PATH):
        _save_hash(_hash_password(DEFAULT_PASSWORD))

    # --- Normal run: read and return the stored hash ---
    with open(ADMIN_JSON_PATH, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    return data.get("password", "")


def _save_hash(new_hash: str) -> None:
    """
    Persist *new_hash* to data/admin.json.
    Overwrites any previous value.
    """
    # Ensure the data/ directory exists (it normally does, but be safe)
    os.makedirs(DATA_DIR, exist_ok=True)

    with open(ADMIN_JSON_PATH, "w", encoding="utf-8") as fh:
        json.dump({"password": new_hash}, fh, indent=2)


def _verify_password(plain_text: str) -> bool:
    """
    Return True if the SHA-256 hash of *plain_text* matches the stored hash.
    """
    stored = _load_stored_hash()
    return _hash_password(plain_text) == stored


# ===========================================================================
# CHANGE PASSWORD DIALOG
# ===========================================================================

def show_change_password_dialog(parent: tk.Misc) -> None:
    """
    Open a modal 'Change Password' dialog.

    Parameters
    ----------
    parent : tk.Misc
        The Tkinter window that will own this dialog (used for centering).
    """
    # -----------------------------------------------------------------------
    # Create modal Toplevel window
    # -----------------------------------------------------------------------
    dlg = tk.Toplevel(parent)
    dlg.title("Change Administrator Password")
    dlg.resizable(False, False)
    dlg.grab_set()          # Block interaction with the parent window
    dlg.configure(bg=THEME_BG)

    # Centre over the parent window
    dlg.update_idletasks()
    dlg.geometry("420x380")
    _centre_window(dlg, 420, 380)

    # -----------------------------------------------------------------------
    # Title bar
    # -----------------------------------------------------------------------
    title_bar = tk.Frame(dlg, bg=THEME_PRIMARY, height=50)
    title_bar.pack(fill="x")
    title_bar.pack_propagate(False)
    tk.Label(
        title_bar,
        text="🔒  Change Password",
        font=("Segoe UI", 13, "bold"),
        bg=THEME_PRIMARY,
        fg=THEME_TEXT,
    ).pack(expand=True)

    # -----------------------------------------------------------------------
    # Form body
    # -----------------------------------------------------------------------
    body = tk.Frame(dlg, bg=THEME_BG, padx=35, pady=20)
    body.pack(fill="both", expand=True)

    # Helper that creates a labelled password entry row
    def _password_row(label_text: str) -> tk.StringVar:
        var = tk.StringVar()
        row = tk.Frame(body, bg=THEME_BG)
        row.pack(fill="x", pady=6)
        tk.Label(
            row,
            text=label_text,
            font=("Segoe UI", 10),
            bg=THEME_BG,
            fg=THEME_TEXT_DARK,
            width=20,
            anchor="w",
        ).pack(side="left")
        entry = tk.Entry(
            row,
            textvariable=var,
            show="●",
            font=("Segoe UI", 10),
            width=22,
            relief="solid",
            bd=1,
        )
        entry.pack(side="left")
        return var, entry

    var_current,  entry_current  = _password_row("Current Password:")
    var_new,      entry_new      = _password_row("New Password:")
    var_confirm,  entry_confirm  = _password_row("Confirm New Password:")

    # -----------------------------------------------------------------------
    # Show-password toggle
    # -----------------------------------------------------------------------
    show_var = tk.BooleanVar(value=False)

    def _toggle_visibility():
        char = "" if show_var.get() else "●"
        for e in (entry_current, entry_new, entry_confirm):
            e.config(show=char)

    tk.Checkbutton(
        body,
        text="Show passwords",
        variable=show_var,
        command=_toggle_visibility,
        bg=THEME_BG,
        fg=THEME_TEXT_DARK,
        font=("Segoe UI", 9),
        activebackground=THEME_BG,
        cursor="hand2",
    ).pack(anchor="w", pady=(4, 0))

    # Feedback label (shown after submit attempt)
    feedback_var = tk.StringVar()
    feedback_lbl = tk.Label(
        body,
        textvariable=feedback_var,
        font=("Segoe UI", 9, "italic"),
        bg=THEME_BG,
        fg=THEME_ACCENT,
        wraplength=340,
    )
    feedback_lbl.pack(pady=(6, 0))

    # -----------------------------------------------------------------------
    # Validation and save logic
    # -----------------------------------------------------------------------
    def _on_save():
        current = var_current.get()
        new_pw  = var_new.get()
        confirm = var_confirm.get()

        # 1. Verify current password
        if not _verify_password(current):
            feedback_var.set("❌  Current password is incorrect.")
            feedback_lbl.config(fg=THEME_ACCENT)
            return

        # 2. Minimum length check
        if len(new_pw) < MIN_PASSWORD_LENGTH:
            feedback_var.set(
                f"❌  New password must be at least {MIN_PASSWORD_LENGTH} characters."
            )
            feedback_lbl.config(fg=THEME_ACCENT)
            return

        # 3. Confirmation match check
        if new_pw != confirm:
            feedback_var.set("❌  New passwords do not match.")
            feedback_lbl.config(fg=THEME_ACCENT)
            return

        # 4. Persist the new hash
        _save_hash(_hash_password(new_pw))
        feedback_var.set("✅  Password changed successfully.")
        feedback_lbl.config(fg=THEME_SECONDARY)

        # Close dialog after a short pause so the user can read the message
        dlg.after(1200, dlg.destroy)

    # -----------------------------------------------------------------------
    # Buttons
    # -----------------------------------------------------------------------
    btn_row = tk.Frame(body, bg=THEME_BG)
    btn_row.pack(pady=(18, 0))

    tk.Button(
        btn_row,
        text="Save Password",
        command=_on_save,
        bg=THEME_SECONDARY,
        fg=THEME_TEXT,
        font=("Segoe UI", 10, "bold"),
        relief="flat",
        padx=14,
        pady=7,
        cursor="hand2",
        activebackground=THEME_SECONDARY,
        activeforeground=THEME_TEXT,
    ).pack(side="left", padx=8)

    tk.Button(
        btn_row,
        text="Cancel",
        command=dlg.destroy,
        bg="#95a5a6",
        fg=THEME_TEXT,
        font=("Segoe UI", 10, "bold"),
        relief="flat",
        padx=14,
        pady=7,
        cursor="hand2",
        activebackground="#7f8c8d",
        activeforeground=THEME_TEXT,
    ).pack(side="left", padx=8)

    # Bind Enter key to save action for convenience
    dlg.bind("<Return>", lambda _e: _on_save())

    # Focus the first field
    entry_current.focus_set()

    # Wait until the dialog is dismissed before returning to the caller
    parent.wait_window(dlg)


# ===========================================================================
# LOGIN WINDOW
# ===========================================================================

class _LoginWindow(tk.Tk):
    """
    Standalone Tk root window shown before the main application loads.

    After __init__ returns, call .mainloop() and then read .login_succeeded
    to find out whether to proceed.

        win = _LoginWindow()
        win.mainloop()
        if win.login_succeeded:
            # open main app
    """

    def __init__(self):
        super().__init__()

        # Public flag: set to True only after a successful login
        self.login_succeeded = False

        # ----------------------------------------------------------------
        # Window chrome
        # ----------------------------------------------------------------
        self.title("Administrator Login")
        self.resizable(False, False)
        self.configure(bg=THEME_BG)
        _centre_window(self, 460, 520)

        # Intercept the window-close button so we can exit cleanly
        self.protocol("WM_DELETE_WINDOW", self._on_exit)

        # Build all widgets
        self._build()

        # Ensure the admin.json file exists (creates it with default hash on
        # first run so _verify_password() always has something to compare)
        _load_stored_hash()

    # ------------------------------------------------------------------
    # Widget construction
    # ------------------------------------------------------------------

    def _build(self):
        """Create and lay out every widget in the login window."""

        # ---- Header / branding bar ----
        header = tk.Frame(self, bg=THEME_PRIMARY, height=120)
        header.pack(fill="x")
        header.pack_propagate(False)

        # School name
        tk.Label(
            header,
            text=SCHOOL_NAME,
            font=("Segoe UI", 13, "bold"),
            bg=THEME_PRIMARY,
            fg=THEME_TEXT,
        ).pack(pady=(18, 0))

        # App title (smaller, beneath school name)
        tk.Label(
            header,
            text=APP_TITLE,
            font=("Segoe UI", 9),
            bg=THEME_PRIMARY,
            fg="#a0b4c8",
        ).pack()

        # Lock icon acting as a simple "logo"
        tk.Label(
            header,
            text="🔐",
            font=("Segoe UI", 28),
            bg=THEME_PRIMARY,
            fg=THEME_TEXT,
        ).pack(pady=(6, 0))

        # ---- Card body ----
        card = tk.Frame(self, bg="white", padx=45, pady=35)
        card.pack(fill="both", expand=True, padx=30, pady=25)

        tk.Label(
            card,
            text="Administrator Login",
            font=("Segoe UI", 14, "bold"),
            bg="white",
            fg=THEME_PRIMARY,
        ).pack(anchor="center", pady=(0, 18))

        # Password label
        tk.Label(
            card,
            text="Password",
            font=("Segoe UI", 10, "bold"),
            bg="white",
            fg=THEME_TEXT_DARK,
        ).pack(anchor="w")

        # Password entry field
        self._pw_var = tk.StringVar()
        self._pw_entry = tk.Entry(
            card,
            textvariable=self._pw_var,
            show="●",
            font=("Segoe UI", 12),
            width=28,
            relief="solid",
            bd=1,
        )
        self._pw_entry.pack(fill="x", ipady=6, pady=(4, 12))

        # Show-password checkbox
        self._show_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            card,
            text="Show Password",
            variable=self._show_var,
            command=self._toggle_show,
            bg="white",
            fg=THEME_TEXT_DARK,
            font=("Segoe UI", 9),
            activebackground="white",
            cursor="hand2",
        ).pack(anchor="w", pady=(0, 16))

        # Feedback label (hidden until needed)
        self._feedback_var = tk.StringVar()
        self._feedback_lbl = tk.Label(
            card,
            textvariable=self._feedback_var,
            font=("Segoe UI", 9, "italic"),
            bg="white",
            fg=THEME_ACCENT,
        )
        self._feedback_lbl.pack(pady=(0, 8))

        # Login button
        tk.Button(
            card,
            text="Login",
            command=self._on_login,
            bg=THEME_SECONDARY,
            fg=THEME_TEXT,
            font=("Segoe UI", 11, "bold"),
            relief="flat",
            pady=9,
            cursor="hand2",
            activebackground=THEME_SECONDARY,
            activeforeground=THEME_TEXT,
            width=24,
        ).pack(fill="x", pady=(0, 8))

        # Exit button
        tk.Button(
            card,
            text="Exit",
            command=self._on_exit,
            bg=THEME_ACCENT,
            fg=THEME_TEXT,
            font=("Segoe UI", 11, "bold"),
            relief="flat",
            pady=9,
            cursor="hand2",
            activebackground="#c0392b",
            activeforeground=THEME_TEXT,
            width=24,
        ).pack(fill="x")

        # ---- Footer hint ----
        tk.Label(
            self,
            text=f"Default password on first run:  Admin123",
            font=("Segoe UI", 8),
            bg=THEME_BG,
            fg="#95a5a6",
        ).pack(pady=(0, 6))

        # Bind Enter key to the login action
        self.bind("<Return>", lambda _e: self._on_login())

        # Put focus in the password field immediately
        self._pw_entry.focus_set()

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------

    def _toggle_show(self):
        """Toggle password visibility when the checkbox changes."""
        self._pw_entry.config(show="" if self._show_var.get() else "●")

    def _on_login(self):
        """Validate the entered password and proceed if correct."""
        entered = self._pw_var.get()

        if not entered:
            # Empty field — prompt user without counting it as a failed attempt
            self._feedback_var.set("Please enter your password.")
            self._feedback_lbl.config(fg=THEME_ACCENT)
            return

        if _verify_password(entered):
            # ✅ Correct password — mark success and close this window
            self.login_succeeded = True
            self.destroy()
        else:
            # ❌ Wrong password — clear the field and show an error message
            self._pw_var.set("")
            self._feedback_var.set("❌  Invalid Password. Please try again.")
            self._feedback_lbl.config(fg=THEME_ACCENT)
            self._pw_entry.focus_set()

    def _on_exit(self):
        """Exit button / window-close: destroy without setting success flag."""
        self.login_succeeded = False
        self.destroy()


# ===========================================================================
# PUBLIC ENTRY POINT
# ===========================================================================

def show_login() -> bool:
    """
    Show the login window and block until it is dismissed.

    Returns
    -------
    bool
        True  — the user entered the correct password; proceed to the app.
        False — the user closed / exited the window without logging in.
    """
    win = _LoginWindow()
    win.mainloop()
    return win.login_succeeded


# ===========================================================================
# UTILITY
# ===========================================================================

def _centre_window(win: tk.Misc, width: int, height: int) -> None:
    """
    Position *win* in the centre of the screen.
    Must be called after update_idletasks() if the window is already mapped.
    """
    screen_w = win.winfo_screenwidth()
    screen_h = win.winfo_screenheight()
    x = (screen_w - width) // 2
    y = (screen_h - height) // 2
    win.geometry(f"{width}x{height}+{x}+{y}")
