"""UI helpers, number/date formatters, styling, and lightweight date picker."""

import calendar
from datetime import datetime, date
import re
import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional

# Indonesian short month names
MONTH_NAMES_ID = {
    1: "Januari",
    2: "Februari",
    3: "Maret",
    4: "April",
    5: "Mei",
    6: "Juni",
    7: "Juli",
    8: "Agustus",
    9: "September",
    10: "Oktober",
    11: "November",
    12: "Desember",
}

DAY_NAMES_ID = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]


# Typography Constants (Strictly sizes 16, 13, 10 for clean hierarchy)
FONT_TITLE = ("Segoe UI", 16, "bold")       # Main window branding title
FONT_SUBTITLE = ("Segoe UI", 13, "bold")    # Section headers, active item title
FONT_BODY = ("Segoe UI", 10)                # Standard body, inputs, table rows, standard buttons
FONT_BODY_BOLD = ("Segoe UI", 10, "bold")   # Table headers, field labels, primary buttons, badges
FONT_MUTED = ("Segoe UI", 9)                # Subtle helper notes / placeholders


def format_number_id(val: Optional[float]) -> str:
    """Format a number into Indonesian format (dots for thousands, comma for decimals).

    Examples:
        1000.0 -> "1.000"
        1250.5 -> "1.250,5"
        -50.25 -> "-50,25"
        0.0    -> "0"
    """
    if val is None:
        return ""
    try:
        f_val = float(val)
    except (ValueError, TypeError):
        return str(val)

    if f_val == 0:
        return "0"

    is_neg = f_val < 0
    abs_val = abs(f_val)

    # Integer check
    if abs_val.is_integer():
        int_str = f"{int(abs_val):,}".replace(",", ".")
        return f"-{int_str}" if is_neg else int_str

    # Float with up to 4 decimal places, trimming trailing zeros
    formatted = f"{abs_val:,.4f}".rstrip("0").rstrip(".")
    parts = formatted.split(".")
    int_part = parts[0].replace(",", ".")
    dec_part = parts[1] if len(parts) > 1 else ""

    result = f"{int_part},{dec_part}" if dec_part else int_part
    return f"-{result}" if is_neg else result


def parse_number_id(text: str) -> float:
    """Parse Indonesian/standard number string into float.

    Handles:
        "1.250,5" -> 1250.5
        "1.250"   -> 1250.0
        "1250,5"  -> 1250.5
        "1250.5"  -> 1250.5
        "50"      -> 50.0
    """
    if text is None:
        raise ValueError("Nilai angka tidak boleh kosong.")
    cleaned = str(text).strip().replace(" ", "")
    if not cleaned:
        raise ValueError("Nilai angka tidak boleh kosong.")

    # Both dot and comma: 1.250,5 -> remove dot, comma to dot
    if "." in cleaned and "," in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    elif "," in cleaned:
        # Only comma: 1250,5 -> 1250.5
        cleaned = cleaned.replace(",", ".")
    else:
        # Only dots: could be 1.000 or 1.000.000 or 12.5
        # If multiple dots, e.g. 1.000.000, definitely thousands separators
        if cleaned.count(".") > 1:
            cleaned = cleaned.replace(".", "")
        elif cleaned.count(".") == 1:
            parts = cleaned.split(".")
            # If 3 digits after dot and integer before dot, treat as thousands separator (e.g. 1.000)
            # unless the user explicitly intended decimal like 12.34
            if len(parts[1]) == 3 and parts[0].isdigit():
                cleaned = cleaned.replace(".", "")

    try:
        return float(cleaned)
    except ValueError:
        raise ValueError(f"Format angka '{text}' tidak valid.")


def validate_numeric_input(new_text: str) -> bool:
    """Validate that text input contains only digits and at most one decimal separator (. or ,)."""
    if new_text == "":
        return True
    cleaned = new_text.replace(",", ".")
    return bool(re.match(r"^\d*\.?\d*$", cleaned))


def make_numeric_entry(entry_widget: ttk.Entry) -> None:
    """Attach key-press validation to restrict entry input to non-negative numbers only."""
    vcmd = (entry_widget.register(validate_numeric_input), "%P")
    entry_widget.configure(validate="key", validatecommand=vcmd)


def format_date_id(iso_date: str) -> str:
    """Convert ISO 'YYYY-MM-DD' to Indonesian 'dd-mm-yyyy'."""
    if not iso_date:
        return ""
    try:
        dt = datetime.strptime(iso_date.strip(), "%Y-%m-%d")
        return dt.strftime("%d-%m-%Y")
    except ValueError:
        return iso_date


def parse_date_to_iso(date_text: str) -> str:
    """Convert user date text ('dd-mm-yyyy', 'dd/mm/yyyy', or 'YYYY-MM-DD') to ISO 'YYYY-MM-DD'."""
    if not date_text:
        raise ValueError("Tanggal tidak boleh kosong.")
    cleaned = date_text.strip()

    # Try common formats
    for fmt in ("%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d", "%d-%m-%y", "%d/%m/%y"):
        try:
            dt = datetime.strptime(cleaned, fmt)
            # Ensure 4-digit year sanity check
            if dt.year < 1900 or dt.year > 2100:
                continue
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue

    raise ValueError(f"Format tanggal '{date_text}' tidak valid. Gunakan format dd-mm-yyyy.")


def apply_custom_styles(root: tk.Tk) -> ttk.Style:
    """Configure modern native ttk styles for application widgets using standard font sizes (16, 13, 10)."""
    style = ttk.Style(root)
    available = style.theme_names()
    if "vista" in available:
        style.theme_use("vista")
    elif "clam" in available:
        style.theme_use("clam")

    # Treeview styling (Body font size 10, clean row spacing)
    style.configure(
        "Treeview",
        font=FONT_BODY,
        rowheight=26,
    )
    style.configure(
        "Treeview.Heading",
        font=FONT_BODY_BOLD,
        padding=4,
    )
    # Windows-style soft selection for crisp readability
    style.map(
        "Treeview",
        background=[("selected", "#CCE8FF")],
        foreground=[("selected", "#000000")],
    )

    # Action buttons (Strictly 10 pt bold / normal - no oversized buttons)
    style.configure(
        "AccentIn.TButton",
        font=FONT_BODY_BOLD,
        padding=(10, 4),
    )
    style.configure(
        "AccentOut.TButton",
        font=FONT_BODY_BOLD,
        padding=(10, 4),
    )
    style.configure(
        "Action.TButton",
        font=FONT_BODY,
        padding=(8, 4),
    )

    # Segmented Tab buttons (10 pt bold for active, 10 pt normal for inactive)
    style.configure(
        "TabActive.TButton",
        font=FONT_BODY_BOLD,
        padding=(14, 5),
    )
    style.configure(
        "TabInactive.TButton",
        font=FONT_BODY,
        padding=(14, 5),
    )

    # Row-level small button (Strictly 31 px height to align with inputs)
    style.configure(
        "RowAction.TButton",
        font=FONT_BODY,
        padding=(4, 3),
    )

    # Base Text Entry & Combobox styling (Standard 31 px height across the app, Segoe UI 10 pt)
    style.configure(
        "TEntry",
        padding=(8, 5),
        font=FONT_BODY,
    )
    style.configure(
        "TCombobox",
        padding=(8, 6),
        font=FONT_BODY,
    )

    # Search Entry styling (Modern comfortable padding, 10 pt font)
    style.configure(
        "Search.TEntry",
        padding=(8, 5),
        font=FONT_BODY,
    )

    return style


class CalendarPopup(tk.Toplevel):
    """Lightweight modal popup calendar using built-in calendar module."""

    def __init__(
        self,
        parent: tk.Widget,
        initial_date: Optional[str] = None,
        on_select: Optional[Callable[[str], None]] = None,
    ):
        super().__init__(parent)
        self.title("Pilih Tanggal")
        self.transient(parent)
        self.resizable(False, False)
        self.grab_set()

        self.on_select = on_select

        # Determine start year and month
        today = date.today()
        self.cur_year = today.year
        self.cur_month = today.month

        if initial_date:
            try:
                dt = datetime.strptime(initial_date.strip(), "%d-%m-%Y")
                self.cur_year = dt.year
                self.cur_month = dt.month
            except ValueError:
                pass

        self._build_ui()
        self._render_calendar()

        # Application icon
        set_window_icon(self)

        # Keyboard shortcuts
        self.bind("<Escape>", lambda e: self.destroy())

        # Center near parent
        self.update_idletasks()
        x = parent.winfo_rootx() + 20
        y = parent.winfo_rooty() + 30
        self.geometry(f"+{x}+{y}")

    def _build_ui(self) -> None:
        header_frame = ttk.Frame(self, padding=6)
        header_frame.pack(fill="x")

        ttk.Button(header_frame, text="<", width=3, command=self._prev_month).pack(side="left")
        self.header_label = ttk.Label(header_frame, text="", font=FONT_SUBTITLE, anchor="center")
        self.header_label.pack(side="left", expand=True, fill="x")
        ttk.Button(header_frame, text=">", width=3, command=self._next_month).pack(side="right")

        self.days_frame = ttk.Frame(self, padding=6)
        self.days_frame.pack()

    def _render_calendar(self) -> None:
        # Clear previous widgets
        for widget in self.days_frame.winfo_children():
            widget.destroy()

        # Header label
        month_name = MONTH_NAMES_ID.get(self.cur_month, str(self.cur_month))
        self.header_label.config(text=f"{month_name} {self.cur_year}")

        # Day column titles (Sen, Sel, ...) - Font size 10 bold
        for col, day_name in enumerate(DAY_NAMES_ID):
            lbl = ttk.Label(self.days_frame, text=day_name, width=4, anchor="center", font=FONT_BODY_BOLD)
            lbl.grid(row=0, column=col, padx=2, pady=2)

        # Weeks matrix from calendar - Font size 10
        cal_matrix = calendar.monthcalendar(self.cur_year, self.cur_month)
        today = date.today()

        for r_idx, week in enumerate(cal_matrix, start=1):
            for c_idx, day_num in enumerate(week):
                if day_num == 0:
                    continue

                is_today = (
                    self.cur_year == today.year
                    and self.cur_month == today.month
                    and day_num == today.day
                )

                btn = tk.Button(
                    self.days_frame,
                    text=str(day_num),
                    width=4,
                    relief="flat",
                    font=FONT_BODY_BOLD if is_today else FONT_BODY,
                    bg="#E3F2FD" if is_today else "#F5F5F5",
                    cursor="hand2",
                    command=lambda d=day_num: self._choose_day(d),
                )
                btn.grid(row=r_idx, column=c_idx, padx=1, pady=1)

    def _prev_month(self) -> None:
        if self.cur_month == 1:
            self.cur_month = 12
            self.cur_year -= 1
        else:
            self.cur_month -= 1
        self._render_calendar()

    def _next_month(self) -> None:
        if self.cur_month == 12:
            self.cur_month = 1
            self.cur_year += 1
        else:
            self.cur_month += 1
        self._render_calendar()

    def _choose_day(self, day: int) -> None:
        chosen_date_str = f"{day:02d}-{self.cur_month:02d}-{self.cur_year}"
        if self.on_select:
            self.on_select(chosen_date_str)
        self.destroy()


class DateEntryWidget(ttk.Frame):
    """Reusable composite widget containing a date entry field and a popup calendar button."""

    def __init__(self, parent: tk.Widget, initial_date: Optional[str] = None, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)

        today_str = datetime.today().strftime("%d-%m-%Y")
        self.var = tk.StringVar(value=initial_date or today_str)

        self.entry = ttk.Entry(self, textvariable=self.var, width=12, font=FONT_BODY)
        self.entry.pack(side="left", fill="x", expand=True)

        self.btn = ttk.Button(
            self,
            text="📅",
            width=3,
            style="RowAction.TButton",
            command=self._open_calendar,
        )
        self.btn.pack(side="left", padx=(3, 0))

    def _open_calendar(self) -> None:
        CalendarPopup(self, initial_date=self.var.get(), on_select=self._on_date_selected)

    def _on_date_selected(self, selected_date: str) -> None:
        self.var.set(selected_date)
        self.entry.focus_set()

    def get(self) -> str:
        """Return raw text value (e.g. '18-11-2026')."""
        return self.var.get().strip()

    def get_iso(self) -> str:
        """Validate and return ISO date string ('YYYY-MM-DD')."""
        return parse_date_to_iso(self.get())

    def get_iso_date(self) -> str:
        """Alias for get_iso."""
        return self.get_iso()

    def set(self, val: str) -> None:
        """Set text value."""
        self.var.set(val)


def set_window_icon(window: tk.Widget) -> None:
    """Set the standard application icon on a window or modal dialog."""
    try:
        from src.config import get_resource_path
        icon_file = get_resource_path("docs/app_icon.ico")
        if icon_file.exists():
            try:
                window.iconbitmap(default=str(icon_file))
            except Exception:
                pass
            try:
                window.iconbitmap(str(icon_file))
            except Exception:
                pass
    except Exception:
        pass

