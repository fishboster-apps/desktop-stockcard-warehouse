"""Modal dialog for configuring and running stock card Excel exports."""

from datetime import datetime
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from typing import Any, Callable, Dict, List, Optional

from src.export.excel_export import (
    export_stock_cards_to_excel,
    get_default_export_filename,
)
from src.db.connection import get_connection
from src.services.report_service import ReportService
from src.ui.helpers import (
    FONT_TITLE,
    FONT_SUBTITLE,
    FONT_BODY,
    FONT_BODY_BOLD,
    set_window_icon,
)

MONTH_OPTIONS = [
    (1, "01 - Januari"),
    (2, "02 - Februari"),
    (3, "03 - Maret"),
    (4, "04 - April"),
    (5, "05 - Mei"),
    (6, "06 - Juni"),
    (7, "07 - Juli"),
    (8, "08 - Agustus"),
    (9, "09 - September"),
    (10, "10 - Oktober"),
    (11, "11 - November"),
    (12, "12 - Desember"),
]


class ExportLoadingDialog(tk.Toplevel):
    """Modal progress dialog indicating ongoing Excel generation."""

    def __init__(self, parent: tk.Widget, title: str = "Mengekspor Data"):
        super().__init__(parent)
        set_window_icon(self)
        self.title(title)
        self.transient(parent)
        self.resizable(False, False)
        self.grab_set()

        # Disable window close button (X) during export
        self.protocol("WM_DELETE_WINDOW", lambda: None)

        self._build_ui()
        self._center_window(parent)

    def _center_window(self, parent: tk.Widget, width: int = 440, height: int = 150) -> None:
        self.update_idletasks()
        try:
            p_x = parent.winfo_rootx()
            p_y = parent.winfo_rooty()
            p_w = parent.winfo_width()
            p_h = parent.winfo_height()
            x = p_x + max(0, (p_w - width) // 2)
            y = p_y + max(0, (p_h - height) // 2)
        except Exception:
            x, y = 200, 200
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _build_ui(self) -> None:
        container = ttk.Frame(self, padding=(20, 14))
        container.pack(fill="both", expand=True)

        self.title_lbl = ttk.Label(
            container,
            text="Sedang membuat file Excel...",
            font=FONT_SUBTITLE,
        )
        self.title_lbl.pack(anchor="w", pady=(0, 10))

        self.progress_bar = ttk.Progressbar(container, mode="determinate", maximum=100)
        self.progress_bar.pack(fill="x", pady=(0, 8))

        self.status_var = tk.StringVar(value="Menyiapkan data mutasi...")
        self.status_lbl = ttk.Label(container, textvariable=self.status_var, font=FONT_BODY, foreground="#555555")
        self.status_lbl.pack(anchor="w")

    def update_progress(self, current: int, total: int, status_text: str = "") -> None:
        if total > 0:
            percentage = min(100, int((current / total) * 100))
            self.progress_bar["value"] = percentage
        if status_text:
            self.status_var.set(status_text)
        self.update_idletasks()


class ExportDialog(tk.Toplevel):
    """Modal dialog allowing user to choose period, scope, and options for Excel export."""

    def __init__(
        self,
        parent: tk.Widget,
        report_service: ReportService,
        selected_item: Optional[Dict[str, Any]] = None,
        active_tab: str = "FINISHED_GOODS",
    ):
        super().__init__(parent)
        set_window_icon(self)
        self.report_service = report_service
        self.selected_item = selected_item
        self.active_tab = active_tab

        self.title("Cetak / Ekspor Kartu Stok (Excel)")
        self.transient(parent)
        self.resizable(False, False)
        self.grab_set()

        self._build_ui()
        self._center_window(parent)

        self.bind("<Escape>", lambda e: self.destroy())

    def _center_window(self, parent: tk.Widget, width: int = 560, height: int = 0) -> None:
        self.minsize(width, 0)
        self.update_idletasks()
        req_h = max(height, self.winfo_reqheight())
        try:
            p_x = parent.winfo_rootx()
            p_y = parent.winfo_rooty()
            p_w = parent.winfo_width()
            p_h = parent.winfo_height()
            x = p_x + max(0, (p_w - width) // 2)
            y = max(20, p_y + 24)
        except Exception:
            x, y = 200, 200
        self.geometry(f"{width}x{req_h}+{x}+{y}")

    def _build_ui(self) -> None:
        now = datetime.now()
        current_year = now.year
        current_month = now.month
        default_start_date = f"{current_year:04d}-{current_month:02d}-01"
        default_end_date = now.strftime("%Y-%m-%d")

        container = ttk.Frame(self, padding=(20, 14))
        container.pack(fill="both", expand=True)

        # Header Title
        ttk.Label(container, text="Cetak / Ekspor Kartu Stok", font=FONT_TITLE).pack(anchor="w", pady=(0, 4))
        ttk.Label(
            container,
            text="Pilih periode dan kategori data untuk diekspor ke file Excel A4.",
            font=FONT_BODY,
            foreground="#666666",
        ).pack(anchor="w", pady=(0, 12))

        # Action Buttons packed first with side="bottom" (Anti-Cutoff Layout Pattern)
        btn_frame = ttk.Frame(container)
        btn_frame.pack(fill="x", side="bottom", pady=(10, 0))

        self.cancel_btn = ttk.Button(btn_frame, text="Batal", style="Action.TButton", command=self.destroy)
        self.cancel_btn.pack(side="right", padx=(8, 0))

        self.export_btn = ttk.Button(
            btn_frame,
            text="📊 Mulai Ekspor Excel",
            style="Action.TButton",
            command=self._on_start_export,
        )
        self.export_btn.pack(side="right")

        # ----------------------------------------------------------------------
        # 1. Pilihan Periode Laporan
        # ----------------------------------------------------------------------
        period_frame = ttk.LabelFrame(container, text=" Periode Laporan ", padding=12)
        period_frame.pack(fill="x", pady=(0, 10))

        self.period_type_var = tk.StringVar(value="MONTHLY")

        # Radio 1: Bulanan
        rb_monthly = ttk.Radiobutton(
            period_frame,
            text="Bulanan",
            value="MONTHLY",
            variable=self.period_type_var,
            command=self._on_period_type_changed,
        )
        rb_monthly.grid(row=0, column=0, sticky="w", pady=(0, 6))

        # Month Selector
        self.month_frame = ttk.Frame(period_frame)
        self.month_frame.grid(row=0, column=1, sticky="w", padx=(16, 0), pady=(0, 6))

        ttk.Label(self.month_frame, text="Bulan: ", font=FONT_BODY).pack(side="left")
        self.month_var = tk.StringVar(value=dict(MONTH_OPTIONS).get(current_month, ""))
        self.month_cb = ttk.Combobox(
            self.month_frame,
            textvariable=self.month_var,
            values=[opt[1] for opt in MONTH_OPTIONS],
            state="readonly",
            width=16,
            font=FONT_BODY,
        )
        self.month_cb.pack(side="left")

        # Radio 2: Tahunan
        rb_annual = ttk.Radiobutton(
            period_frame,
            text="Tahunan",
            value="ANNUAL",
            variable=self.period_type_var,
            command=self._on_period_type_changed,
        )
        rb_annual.grid(row=1, column=0, sticky="w", pady=(0, 6))

        # Year Selector (shared by Bulanan & Tahunan)
        self.year_frame = ttk.Frame(period_frame)
        self.year_frame.grid(row=1, column=1, sticky="w", padx=(16, 0), pady=(0, 6))

        ttk.Label(self.year_frame, text="Tahun: ", font=FONT_BODY).pack(side="left")
        self.year_var = tk.IntVar(value=current_year)
        self.year_spin = ttk.Combobox(
            self.year_frame,
            textvariable=self.year_var,
            values=[str(y) for y in range(2020, 2051)],
            state="readonly",
            width=8,
            font=FONT_BODY,
        )
        self.year_spin.pack(side="left")

        # Radio 3: Rentang Tanggal Khusus
        rb_custom = ttk.Radiobutton(
            period_frame,
            text="Rentang Tanggal",
            value="CUSTOM",
            variable=self.period_type_var,
            command=self._on_period_type_changed,
        )
        rb_custom.grid(row=2, column=0, sticky="w")

        # Custom Date Range Inputs
        self.custom_date_frame = ttk.Frame(period_frame)
        self.custom_date_frame.grid(row=2, column=1, sticky="w", padx=(16, 0))

        ttk.Label(self.custom_date_frame, text="Dari: ", font=FONT_BODY).pack(side="left")
        self.start_date_var = tk.StringVar(value=default_start_date)
        self.start_date_entry = ttk.Entry(
            self.custom_date_frame,
            textvariable=self.start_date_var,
            width=11,
            font=FONT_BODY,
        )
        self.start_date_entry.pack(side="left")

        ttk.Label(self.custom_date_frame, text="  s/d  ", font=FONT_BODY).pack(side="left")
        self.end_date_var = tk.StringVar(value=default_end_date)
        self.end_date_entry = ttk.Entry(
            self.custom_date_frame,
            textvariable=self.end_date_var,
            width=11,
            font=FONT_BODY,
        )
        self.end_date_entry.pack(side="left")

        # ----------------------------------------------------------------------
        # 2. Filter Keterangan (Opsional)
        # ----------------------------------------------------------------------
        filter_frame = ttk.LabelFrame(container, text=" Filter Keterangan (Opsional) ", padding=10)
        filter_frame.pack(fill="x", pady=(0, 10))

        kw_row = ttk.Frame(filter_frame)
        kw_row.pack(fill="x", pady=(0, 4))

        self.use_keyword_var = tk.BooleanVar(value=False)
        self.keyword_cb = ttk.Checkbutton(
            kw_row,
            text="Filter berdasarkan keterangan:",
            variable=self.use_keyword_var,
            command=self._on_keyword_toggle,
        )
        self.keyword_cb.pack(side="left")

        self.keyword_var = tk.StringVar(value="")
        self.keyword_entry = ttk.Entry(kw_row, textvariable=self.keyword_var, font=FONT_BODY, state="disabled")
        self.keyword_entry.pack(side="left", fill="x", expand=True, padx=(6, 0))

        ttk.Label(
            filter_frame,
            text="* Pisahkan dengan titik koma (;) jika lebih dari satu kata kunci (misal: Galih; Makmur).\n  Jika aktif, kolom Sisa & Saldo Awal akan ditiadakan.",
            font=("Segoe UI", 8, "italic"),
            foreground="#555555",
        ).pack(anchor="w")

        # ----------------------------------------------------------------------
        # 3. Lingkup & Kategori Data
        # ----------------------------------------------------------------------
        scope_frame = ttk.LabelFrame(container, text=" Lingkup & Kategori Data ", padding=10)
        scope_frame.pack(fill="x", pady=(0, 10))

        # Determine default scope
        if self.selected_item:
            default_scope = "SELECTED"
        elif self.active_tab == "RAW_MATERIAL":
            default_scope = "RAW_MATERIAL"
        else:
            default_scope = "FINISHED_GOODS"

        self.scope_var = tk.StringVar(value=default_scope)
        self._scope_options: List[tuple[str, str]] = []
        if self.selected_item:
            code_display = f" [{self.selected_item['code']}]" if self.selected_item.get("code") else ""
            self._scope_options.append(
                ("SELECTED", f"Item Terpilih Saja: {self.selected_item['name']}{code_display}")
            )
        self._scope_options.extend([
            ("FINISHED_GOODS", "Semua Produk Jadi (1 File Excel)"),
            ("RAW_MATERIAL", "Semua Bahan Baku (1 File Excel)"),
            ("BOTH", "Seluruh Item (Produk Jadi & Bahan Baku - 2 File Terpisah)"),
        ])
        self._scope_label_to_val = {lbl: val for val, lbl in self._scope_options}
        self._scope_val_to_label = {val: lbl for val, lbl in self._scope_options}

        scope_row = ttk.Frame(scope_frame)
        scope_row.pack(fill="x", pady=(0, 2))
        ttk.Label(scope_row, text="Lingkup:", font=FONT_BODY).pack(side="left", padx=(0, 8))
        self.scope_label_var = tk.StringVar(value=self._scope_val_to_label.get(default_scope, ""))
        self.scope_cb = ttk.Combobox(
            scope_row,
            textvariable=self.scope_label_var,
            values=[lbl for _, lbl in self._scope_options],
            state="readonly",
            font=FONT_BODY,
        )
        self.scope_cb.pack(side="left", fill="x", expand=True)

        def _on_scope_cb_changed(_e=None) -> None:
            val = self._scope_label_to_val.get(self.scope_label_var.get())
            if val:
                self.scope_var.set(val)
            self._update_export_options_state()

        self.scope_cb.bind("<<ComboboxSelected>>", _on_scope_cb_changed)

        ttk.Separator(scope_frame, orient="horizontal").pack(fill="x", pady=6)

        # Primer Checkboxes
        self.skip_empty_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(
            scope_frame,
            text="Lewati item tanpa mutasi transaksi & saldo awal 0",
            variable=self.skip_empty_var,
        ).pack(anchor="w")

        self.include_summary_var = tk.BooleanVar(value=True)
        self.include_summary_cb = ttk.Checkbutton(
            scope_frame,
            text="Sertakan sheet Ringkasan (Rekapitulasi)",
            variable=self.include_summary_var,
        )
        self.include_summary_cb.pack(anchor="w", pady=(2, 0))

        # Collapsible Opsi Lanjutan (default collapsed)
        self._adv_expanded = tk.BooleanVar(value=False)
        self._adv_toggle = ttk.Label(
            scope_frame,
            text="▶ Opsi Lanjutan",
            font=FONT_BODY_BOLD,
            cursor="hand2",
        )
        self._adv_toggle.pack(anchor="w", pady=(6, 0))

        self._adv_frame = ttk.Frame(scope_frame)

        self.only_summary_var = tk.BooleanVar(value=False)
        self.only_summary_cb = ttk.Checkbutton(
            self._adv_frame,
            text="Hanya cetak sheet Ringkasan (tanpa detail kartu stok)",
            variable=self.only_summary_var,
            command=self._update_export_options_state,
        )
        self.only_summary_cb.pack(anchor="w", pady=(2, 0))

        self.include_price_var = tk.BooleanVar(value=False)
        self.include_price_cb = ttk.Checkbutton(
            self._adv_frame,
            text="Sertakan Data Harga & Pengeluaran",
            variable=self.include_price_var,
        )
        self.include_price_cb.pack(anchor="w", pady=(2, 0))

        self.split_monthly_var = tk.BooleanVar(value=True)
        self.split_monthly_cb = ttk.Checkbutton(
            self._adv_frame,
            text="Pisahkan tabel per bulan (khusus Tahunan atau Rentang Lintas Bulan)",
            variable=self.split_monthly_var,
        )
        self.split_monthly_cb.pack(anchor="w", pady=(2, 0))

        def _toggle_adv(_e=None) -> None:
            exp = not self._adv_expanded.get()
            self._adv_expanded.set(exp)
            if exp:
                self._adv_toggle.config(text="▼ Opsi Lanjutan")
                self._adv_frame.pack(fill="x", after=self._adv_toggle)
            else:
                self._adv_toggle.config(text="▶ Opsi Lanjutan")
                self._adv_frame.pack_forget()
            self.geometry("")

        self._adv_toggle.bind("<Button-1>", _toggle_adv)

        # Set initial widget states based on default period type (MONTHLY)
        self._on_period_type_changed()

    def _on_keyword_toggle(self) -> None:
        if self.use_keyword_var.get():
            self.keyword_entry.config(state="normal")
            self.keyword_entry.focus_set()
        else:
            self.keyword_entry.config(state="disabled")
        self._update_split_monthly_state()

    def _update_split_monthly_state(self) -> None:
        self._update_export_options_state()

    def _update_export_options_state(self) -> None:
        """Enforce anti-collision rules across export checkboxes."""
        if not hasattr(self, "split_monthly_cb"):
            return
        scope = self.scope_var.get()
        p_type = self.period_type_var.get()

        if scope == "SELECTED":
            self.only_summary_var.set(False)
            self.only_summary_cb.config(state="disabled")
        else:
            self.only_summary_cb.config(state="normal")

        is_fg_only = scope == "FINISHED_GOODS" or (
            scope == "SELECTED" and (self.selected_item or {}).get("type") != "RAW_MATERIAL"
        )
        if is_fg_only:
            self.include_price_var.set(False)
            self.include_price_cb.config(state="disabled")
        else:
            self.include_price_cb.config(state="normal")

        only_sum = self.only_summary_var.get()
        if only_sum:
            self.include_summary_var.set(True)
            self.include_summary_cb.config(state="disabled")
            self.split_monthly_cb.config(state="disabled")
        else:
            self.include_summary_cb.config(state="normal")
            if p_type in ("ANNUAL", "CUSTOM"):
                self.split_monthly_cb.config(state="normal")
            else:
                self.split_monthly_cb.config(state="disabled")

    def _on_period_type_changed(self) -> None:
        p_type = self.period_type_var.get()
        if p_type == "ANNUAL":
            self.month_cb.config(state="disabled")
            self.year_spin.config(state="normal")
            self.start_date_entry.config(state="disabled")
            self.end_date_entry.config(state="disabled")
        elif p_type == "CUSTOM":
            self.month_cb.config(state="disabled")
            self.year_spin.config(state="disabled")
            self.start_date_entry.config(state="normal")
            self.end_date_entry.config(state="normal")
        else:  # MONTHLY
            self.month_cb.config(state="readonly")
            self.year_spin.config(state="normal")
            self.start_date_entry.config(state="disabled")
            self.end_date_entry.config(state="disabled")
        self._update_split_monthly_state()

    def _get_selected_month_num(self) -> int:
        selected_text = self.month_var.get()
        for num, text in MONTH_OPTIONS:
            if text == selected_text:
                return num
        return datetime.now().month

    def _on_start_export(self) -> None:
        period_type = self.period_type_var.get()
        year = self.year_var.get()
        month = self._get_selected_month_num()
        scope = self.scope_var.get()
        skip_empty = self.skip_empty_var.get()

        if self.use_keyword_var.get():
            raw_kw = self.keyword_var.get().strip()
            if not raw_kw:
                messagebox.showwarning(
                    "Kata Kunci Kosong",
                    "Silakan masukkan kata kunci keterangan yang ingin difilter, atau hilangkan centang filter keterangan.",
                    parent=self,
                )
                self.keyword_entry.focus_set()
                return
            keyword = raw_kw
        else:
            keyword = None

        start_date = None
        end_date = None

        if period_type == "CUSTOM":
            start_date = self.start_date_var.get().strip()
            end_date = self.end_date_var.get().strip()
            try:
                dt_start = datetime.strptime(start_date, "%Y-%m-%d")
                dt_end = datetime.strptime(end_date, "%Y-%m-%d")
            except ValueError:
                messagebox.showerror(
                    "Format Tanggal Salah",
                    "Format tanggal harus YYYY-MM-DD (contoh: 2026-10-01).",
                    parent=self,
                )
                return
            if dt_start > dt_end:
                messagebox.showerror(
                    "Rentang Tanggal Salah",
                    "Dari Tanggal tidak boleh lebih besar dari Sampai Tanggal.",
                    parent=self,
                )
                return
        else:
            if year < 2000 or year > 2100:
                messagebox.showerror("Kesalahan", "Tahun tidak valid. Harap masukkan tahun antara 2000 dan 2100.", parent=self)
                return

        # ----------------------------------------------------------------------
        # Determine Destination Path(s)
        # ----------------------------------------------------------------------
        if scope == "BOTH":
            # 2 files will be created in chosen folder
            target_dir = filedialog.askdirectory(
                title="Pilih Folder Penyimpanan 2 File Excel",
                parent=self,
            )
            if not target_dir:
                return

            fn_fg = get_default_export_filename(
                period_type, year=year, month=month, category_label="PRODUK JADI",
                start_date=start_date, end_date=end_date, keyword=keyword
            )
            fn_rm = get_default_export_filename(
                period_type, year=year, month=month, category_label="BAHAN BAKU",
                start_date=start_date, end_date=end_date, keyword=keyword
            )
            export_tasks = [
                ("FINISHED_GOODS", Path(target_dir) / fn_fg, "Produk Jadi"),
                ("RAW_MATERIAL", Path(target_dir) / fn_rm, "Bahan Baku"),
            ]
            dest_display = str(Path(target_dir).resolve())
            is_folder_mode = True

        elif scope == "SELECTED":
            # 1 single item
            cat_label = "PRODUK JADI" if self.selected_item.get("type") == "FINISHED_GOODS" else "BAHAN BAKU"
            default_fn = get_default_export_filename(
                period_type, year=year, month=month, category_label=cat_label,
                item_code=self.selected_item.get("code"),
                start_date=start_date, end_date=end_date, keyword=keyword
            )
            save_path = filedialog.asksaveasfilename(
                title="Simpan File Kartu Stok Excel",
                initialfile=default_fn,
                defaultextension=".xlsx",
                filetypes=[("Excel Files", "*.xlsx")],
                parent=self,
            )
            if not save_path:
                return
            export_tasks = [("SELECTED", Path(save_path), self.selected_item["name"])]
            dest_display = str(Path(save_path).resolve())
            is_folder_mode = False

        else:
            # Single category: FINISHED_GOODS or RAW_MATERIAL
            cat_label = "PRODUK JADI" if scope == "FINISHED_GOODS" else "BAHAN BAKU"
            default_fn = get_default_export_filename(
                period_type, year=year, month=month, category_label=cat_label,
                start_date=start_date, end_date=end_date, keyword=keyword
            )
            save_path = filedialog.asksaveasfilename(
                title=f"Simpan File Excel {cat_label.title()}",
                initialfile=default_fn,
                defaultextension=".xlsx",
                filetypes=[("Excel Files", "*.xlsx")],
                parent=self,
            )
            if not save_path:
                return
            export_tasks = [(scope, Path(save_path), cat_label.title())]
            dest_display = str(Path(save_path).resolve())
            is_folder_mode = False

        split_monthly = self.split_monthly_var.get()
        include_summary = self.include_summary_var.get()
        only_summary = self.only_summary_var.get()
        include_price = self.include_price_var.get()

        # Check if current connection is in-memory on the main thread to ensure complete thread safety
        is_memory_db = False
        if self.report_service._conn is not None:
            try:
                cur = self.report_service._conn.cursor()
                cur.execute("PRAGMA database_list;")
                rows = cur.fetchall()
                for r in rows:
                    try:
                        fp = r["file"]
                    except Exception:
                        fp = r[2]
                    if not fp or fp == ":memory:":
                        is_memory_db = True
                        break
            except Exception:
                pass

        # ----------------------------------------------------------------------
        # Launch Worker Thread with Visual Loading Indicator via Queue
        # ----------------------------------------------------------------------
        loading_dialog = ExportLoadingDialog(self, title="Mengekspor Kartu Stok")
        msg_queue: queue.Queue = queue.Queue()

        def _worker():
            worker_conn = None
            try:
                if is_memory_db:
                    worker_service = self.report_service
                else:
                    worker_conn = get_connection(check_same_thread=False)
                    worker_service = ReportService(conn=worker_conn)

                for task_idx, (task_type, file_path, label_name) in enumerate(export_tasks, start=1):
                    msg_queue.put(
                        ("progress", task_idx - 1, len(export_tasks), f"Menyiapkan data {label_name}...")
                    )

                    if task_type == "SELECTED":
                        if period_type == "CUSTOM":
                            cards = [worker_service.get_custom_period_stock_card(
                                self.selected_item["id"], start_date, end_date, keyword=keyword
                            )]
                        elif period_type == "ANNUAL":
                            cards = [worker_service.get_annual_stock_card(
                                self.selected_item["id"], year, keyword=keyword
                            )]
                        else:
                            cards = [worker_service.get_monthly_stock_card(
                                self.selected_item["id"], month, year, keyword=keyword
                            )]
                    else:
                        if period_type == "CUSTOM":
                            cards = worker_service.get_multiple_custom_stock_cards(
                                start_date=start_date, end_date=end_date, item_type=task_type,
                                skip_empty=skip_empty, keyword=keyword
                            )
                        elif period_type == "ANNUAL":
                            cards = worker_service.get_multiple_annual_stock_cards(
                                year=year, item_type=task_type, skip_empty=skip_empty, keyword=keyword
                            )
                        else:
                            cards = worker_service.get_multiple_monthly_stock_cards(
                                month=month, year=year, item_type=task_type, skip_empty=skip_empty, keyword=keyword
                            )

                    msg_queue.put(
                        ("progress", task_idx, len(export_tasks), f"Menulis {len(cards)} sheet ke file {label_name}...")
                    )

                    export_stock_cards_to_excel(
                        cards,
                        file_path,
                        split_monthly=split_monthly,
                        include_summary=include_summary,
                        only_summary=only_summary,
                        include_price=include_price,
                    )

                msg_queue.put(("success", dest_display, is_folder_mode))
            except Exception as e:
                msg_queue.put(("error", str(e)))
            finally:
                if worker_conn is not None:
                    try:
                        worker_conn.close()
                    except Exception:
                        pass

        def _on_success(path_str: str, is_folder: bool):
            loading_dialog.destroy()
            msg = (
                f"Ekspor Excel berhasil disimpan di:\n\n{path_str}\n\n"
                "Apakah Anda ingin langsung membuka lokasi file ini?"
            )
            open_now = messagebox.askyesno("Ekspor Selesai", msg, icon="info", parent=self)
            if open_now:
                try:
                    if sys.platform == "win32":
                        os.startfile(path_str)
                    else:
                        subprocess.Popen(["xdg-open", path_str])
                except Exception as ex:
                    messagebox.showwarning("Peringatan", f"Tidak dapat membuka lokasi file secara otomatis: {ex}")
            self.destroy()

        def _on_error(err_msg: str):
            loading_dialog.destroy()
            messagebox.showerror("Gagal Ekspor", f"Terjadi kesalahan saat mengekspor kartu stok:\n{err_msg}", parent=self)

        def _poll_queue():
            try:
                while True:
                    msg = msg_queue.get_nowait()
                    tag = msg[0]
                    if tag == "progress":
                        loading_dialog.update_progress(msg[1], msg[2], msg[3])
                    elif tag == "success":
                        _on_success(msg[1], msg[2])
                        return
                    elif tag == "error":
                        _on_error(msg[1])
                        return
            except queue.Empty:
                pass

            if self.winfo_exists():
                self.after(50, _poll_queue)

        threading.Thread(target=_worker, daemon=True).start()
        self.after(50, _poll_queue)
