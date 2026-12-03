"""Modal dialog for business analytics, inventory health, and movement velocity.

Engineered for high performance and low resource consumption on low-spec hardware:
- Background worker threading (Anti-freeze / non-blocking UI).
- Indeterminate visual loading indicator with informative status feedback.
- SQLite compiled query aggregation with annual and monthly periods.
- Pure Tkinter lightweight canvas visual bars (3 visual panes for Finished Goods, 2 for Raw Material).
- Fullscreen/maximized support and dialog image capture (JPEG).
"""

from datetime import datetime, date
import os
import queue
import sqlite3
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from typing import Any, Dict, List, Optional

from src.db.connection import get_connection
from src.services.dashboard_service import DashboardService
from src.ui.helpers import (
    FONT_TITLE,
    FONT_SUBTITLE,
    FONT_BODY,
    FONT_BODY_BOLD,
    FONT_MUTED,
    format_number_id,
    set_window_icon,
)

# Period dropdown options (Annual + 12 Months)
PERIOD_OPTIONS = [
    (0, "📅 Setahun Penuh"),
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


class DashboardDialog(tk.Toplevel):
    """Standalone analytics dashboard window with non-blocking async data loading."""

    def __init__(
        self,
        parent: tk.Widget,
        active_category: str = "FINISHED_GOODS",
        conn: Optional[sqlite3.Connection] = None,
    ):
        super().__init__(parent)
        self.parent = parent
        self.conn = conn

        self.title("Dashboard Analisis & Monitoring Stok")
        self.resizable(True, True)
        self.minsize(960, 580)

        # State variables
        self.active_category = active_category if active_category in ("FINISHED_GOODS", "RAW_MATERIAL") else "FINISHED_GOODS"
        today = date.today()
        self.selected_month = today.month
        self.selected_year = today.year

        self._req_counter = 0
        self._is_loading = False
        self._queue: queue.Queue = queue.Queue()

        # Service
        self.service = DashboardService(conn=self.conn)

        # Set standard application icon on dialog window
        set_window_icon(self)

        # Build UI layout
        self._build_ui()
        self._center_window(parent)

        # Maximize to full screen (Windows zoomed state - fully supported without transient)
        try:
            self.state("zoomed")
        except Exception:
            pass

        # Hotkeys
        self.bind("<Escape>", lambda e: self._on_close())
        self.bind("<F5>", lambda e: self._refresh_data())
        self.bind("<Control-s>", lambda e: self._export_as_image())
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        # Set grab after geometry is arranged
        self.grab_set()

        # Initial data load
        self._refresh_data()

    def _center_window(self, parent: tk.Widget) -> None:
        self.update_idletasks()
        try:
            s_w = self.winfo_screenwidth()
            s_h = self.winfo_screenheight()
            width = min(1180, s_w - 40)
            height = min(680, s_h - 90)
            x = max(0, (s_w - width) // 2)
            y = max(0, (s_h - height) // 2 - 20)
            self.geometry(f"{width}x{height}+{x}+{y}")
        except Exception:
            self.geometry("1100x640+100+50")

    def _build_ui(self) -> None:
        # Main shell container with padding
        self.shell = ttk.Frame(self, padding=(16, 10, 16, 10))
        self.shell.pack(fill="both", expand=True)

        # 1. Top Header & Filter Bar
        self._build_header(self.shell)

        # Separator line
        ttk.Separator(self.shell, orient="horizontal").pack(fill="x", pady=(6, 8))

        # 2. Bottom Footer (PACK FIRST AT BOTTOM TO ALWAYS BE ANCHORED & VISIBLE!)
        self._build_footer(self.shell)

        # 3. Main Dynamic Workspace (Holds loading frame & content frame in remaining space)
        self.workspace = ttk.Frame(self.shell)
        self.workspace.pack(fill="both", expand=True)

        self._build_loading_state(self.workspace)
        self._build_content_state(self.workspace)

    # --------------------------------------------------------------------------
    # Header & Filter Toolbar
    # --------------------------------------------------------------------------
    def _build_header(self, parent: ttk.Frame) -> None:
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill="x")

        # Left: Branding & Subtitle
        left_box = ttk.Frame(header_frame)
        left_box.pack(side="left", anchor="w")

        title_lbl = ttk.Label(
            left_box,
            text="📊 Dashboard Analisis & Monitoring Stok",
            font=FONT_TITLE,
        )
        title_lbl.pack(anchor="w")

        subtitle_lbl = ttk.Label(
            left_box,
            text="Ringkasan perputaran inventaris, stok kritis & analisis jalur distribusi",
            font=FONT_BODY,
            foreground="#666666",
        )
        subtitle_lbl.pack(anchor="w", pady=(2, 0))

        # Right: Filter controls (Category Dropdown, Month Dropdown, Year Input, Refresh)
        self.filter_box = ttk.Frame(header_frame)
        self.filter_box.pack(side="right", anchor="e")

        # Category Dropdown
        ttk.Label(self.filter_box, text="Kategori:", font=FONT_BODY_BOLD).pack(side="left", padx=(0, 6))

        self.cat_combo_var = tk.StringVar(
            value="Produk Jadi" if self.active_category == "FINISHED_GOODS" else "Bahan Baku"
        )
        self.cat_combo = ttk.Combobox(
            self.filter_box,
            textvariable=self.cat_combo_var,
            values=["Produk Jadi", "Bahan Baku"],
            state="readonly",
            width=13,
            font=FONT_BODY,
        )
        self.cat_combo.pack(side="left", padx=(0, 10))
        self.cat_combo.bind("<<ComboboxSelected>>", self._on_category_dropdown_selected)

        # Separator
        ttk.Separator(self.filter_box, orient="vertical").pack(side="left", fill="y", padx=8, pady=4)

        # Period: Month Combobox (includes '📅 Setahun Penuh')
        ttk.Label(self.filter_box, text="Periode:", font=FONT_BODY_BOLD).pack(side="left", padx=(0, 6))

        self.month_combo_var = tk.StringVar()
        for m_num, m_label in PERIOD_OPTIONS:
            if m_num == self.selected_month:
                self.month_combo_var.set(m_label)
                break

        self.month_combo = ttk.Combobox(
            self.filter_box,
            textvariable=self.month_combo_var,
            values=[label for _, label in PERIOD_OPTIONS],
            state="readonly",
            width=17,
            font=FONT_BODY,
        )
        self.month_combo.pack(side="left", padx=(0, 6))
        self.month_combo.bind("<<ComboboxSelected>>", self._on_period_change)

        # Period: Year Combobox (Exact matching height with Month and Category dropdowns)
        self.year_var = tk.StringVar(value=str(self.selected_year))
        year_choices = [str(y) for y in range(2020, 2036)]
        self.year_combo = ttk.Combobox(
            self.filter_box,
            textvariable=self.year_var,
            values=year_choices,
            width=6,
            font=FONT_BODY,
        )
        self.year_combo.pack(side="left", padx=(0, 8))
        self.year_combo.bind("<<ComboboxSelected>>", self._on_period_change)
        self.year_combo.bind("<Return>", lambda e: self._on_period_change())
        self.year_combo.bind("<FocusOut>", lambda e: self._on_period_change())

        # Refresh button
        self.btn_refresh = ttk.Button(
            self.filter_box,
            text="🔄",
            style="Action.TButton",
            command=self._refresh_data,
        )
        self.btn_refresh.pack(side="left")

    def _on_category_dropdown_selected(self, event=None) -> None:
        if self._is_loading:
            return
        selected = self.cat_combo_var.get()
        new_cat = "FINISHED_GOODS" if "Produk" in selected else "RAW_MATERIAL"
        if self.active_category == new_cat:
            return
        self.active_category = new_cat
        self._refresh_data()

    def _on_period_change(self, event=None) -> None:
        if self._is_loading:
            return
        selected_label = self.month_combo_var.get()
        for m_num, m_label in PERIOD_OPTIONS:
            if m_label == selected_label:
                self.selected_month = m_num
                break
        try:
            val = int(self.year_var.get().strip())
            if 2000 <= val <= 2099:
                self.selected_year = val
        except ValueError:
            self.year_var.set(str(self.selected_year))

        self._refresh_data()

    # --------------------------------------------------------------------------
    # Loading State (Visual Feedback)
    # --------------------------------------------------------------------------
    def _build_loading_state(self, parent: ttk.Frame) -> None:
        self.loading_frame = ttk.Frame(parent)

        center_box = ttk.Frame(self.loading_frame)
        center_box.place(relx=0.5, rely=0.45, anchor="center")

        self.loading_title_lbl = ttk.Label(
            center_box,
            text="⏳ Memuat Data Analisis & Perputaran Stok...",
            font=FONT_SUBTITLE,
        )
        self.loading_title_lbl.pack(pady=(0, 10))

        self.prog_bar = ttk.Progressbar(
            center_box,
            mode="indeterminate",
            length=340,
        )
        self.prog_bar.pack(pady=(0, 8))

        self.loading_sub_lbl = ttk.Label(
            center_box,
            text="Sedang menghitung agregasi saldo, mutasi keluar, dan destinasi distribusi...",
            font=FONT_BODY,
            foreground="#666666",
        )
        self.loading_sub_lbl.pack()

    # --------------------------------------------------------------------------
    # Content State (KPIs, Charts, Table)
    # --------------------------------------------------------------------------
    def _build_content_state(self, parent: ttk.Frame) -> None:
        self.content_frame = ttk.Frame(parent)

        # 1. Row: 4 KPI Cards
        self._build_kpi_cards(self.content_frame)

        # 2. Row: Visual Split (Fast Moving vs Keterangan vs Distribusi)
        self._build_visual_panes(self.content_frame)

        # 3. Row: Actionable Attention Table
        self._build_attention_table(self.content_frame)

    def _build_kpi_cards(self, parent: ttk.Frame) -> None:
        kpi_container = ttk.Frame(parent)
        kpi_container.pack(fill="x", pady=(0, 8))

        for col in range(4):
            kpi_container.columnconfigure(col, weight=1, uniform="kpi")

        self.kpi_cards: Dict[str, ttk.LabelFrame] = {}
        self.kpi_labels: Dict[str, Dict[str, ttk.Label]] = {}

        kpi_defs = [
            ("total_skus", "Total SKU Terdaftar", "0 Item", "Aktif di database", "#1b6ec2"),
            ("critical_items", "Stok Kritis / Minus", "0 Item", "Saldo ≤ 0 butuh restock", "#c00000"),
            ("dead_stock", "Dead Stock (>30 Hari)", "0 Item", "Saldo > 0 tanpa mutasi keluar", "#d97706"),
            ("total_out_period", "Total Keluar Periode Ini", "0 Unit", "Volume keluar bulan ini", "#107c41"),
        ]

        for idx, (key, title, default_val, sub_text, accent_color) in enumerate(kpi_defs):
            card = ttk.LabelFrame(kpi_container, text=f"  {title}  ", padding=(10, 5, 10, 6))
            card.grid(row=0, column=idx, padx=4 if idx > 0 else (0, 4), sticky="nsew")
            self.kpi_cards[key] = card

            val_lbl = ttk.Label(card, text=default_val, font=("Segoe UI", 16, "bold"), foreground=accent_color)
            val_lbl.pack(anchor="w")

            sub_lbl = ttk.Label(card, text=sub_text, font=FONT_MUTED, foreground="#666666")
            sub_lbl.pack(anchor="w", pady=(1, 0))

            self.kpi_labels[key] = {"val": val_lbl, "sub": sub_lbl, "accent": accent_color}

    def _build_visual_panes(self, parent: ttk.Frame) -> None:
        self.visual_container = ttk.Frame(parent)
        self.visual_container.pack(fill="x", pady=(0, 8))

        # 1. Top 5 Fast-Moving Items
        self.fast_moving_frame = ttk.LabelFrame(
            self.visual_container,
            text="  🔥 Top 5 Fast-Moving Items  ",
            padding=(8, 4, 8, 4),
        )
        self.fast_moving_canvas = tk.Canvas(
            self.fast_moving_frame,
            height=130,
            bg="#ffffff",
            highlightthickness=1,
            highlightbackground="#e0e0e0",
        )
        self.fast_moving_canvas.pack(fill="both", expand=True)

        # 2. Top 5 Keterangan (Pelanggan / Keperluan Pemakaian)
        self.keterangan_frame = ttk.LabelFrame(
            self.visual_container,
            text="  👤 Top 5 Pelanggan / Mitra (Keterangan)  ",
            padding=(8, 4, 8, 4),
        )
        self.keterangan_canvas = tk.Canvas(
            self.keterangan_frame,
            height=130,
            bg="#ffffff",
            highlightthickness=1,
            highlightbackground="#e0e0e0",
        )
        self.keterangan_canvas.pack(fill="both", expand=True)

        # 3. Top 5 Destinasi Pengiriman (Wilayah Distribusi - Khusus Produk Jadi)
        self.dist_frame = ttk.LabelFrame(
            self.visual_container,
            text="  📍 Top 5 Destinasi Pengiriman (Wilayah)  ",
            padding=(8, 4, 8, 4),
        )
        self.dist_canvas = tk.Canvas(
            self.dist_frame,
            height=130,
            bg="#ffffff",
            highlightthickness=1,
            highlightbackground="#e0e0e0",
        )
        self.dist_canvas.pack(fill="both", expand=True)

    def _build_attention_table(self, parent: ttk.Frame) -> None:
        table_frame = ttk.LabelFrame(
            parent,
            text="  ⚠️ Daftar Item Memerlukan Perhatian Operasional & Pengadaan  ",
            padding=(10, 4, 10, 4),
        )
        table_frame.pack(fill="both", expand=True)

        cols = ("status", "code", "name", "balance", "unit", "last_out", "days")
        self.tree = ttk.Treeview(
            table_frame,
            columns=cols,
            show="headings",
            height=4,
            selectmode="browse",
        )

        self.tree.heading("status", text="Status")
        self.tree.heading("code", text="Kode")
        self.tree.heading("name", text="Nama Item")
        self.tree.heading("balance", text="Sisa Stok")
        self.tree.heading("unit", text="Satuan")
        self.tree.heading("last_out", text="Keluar Terakhir")
        self.tree.heading("days", text="Keterangan / Status Operasional")

        self.tree.column("status", width=110, anchor="center")
        self.tree.column("code", width=110, anchor="w")
        self.tree.column("name", width=260, anchor="w")
        self.tree.column("balance", width=100, anchor="e")
        self.tree.column("unit", width=80, anchor="center")
        self.tree.column("last_out", width=120, anchor="center")
        self.tree.column("days", width=220, anchor="w")

        scroll_y = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll_y.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scroll_y.pack(side="right", fill="y")

        # Color tags
        self.tree.tag_configure("tag_minus", foreground="#c00000")
        self.tree.tag_configure("tag_habis", foreground="#b45309")
        self.tree.tag_configure("tag_dead", foreground="#4b5563")

    def _build_footer(self, parent: ttk.Frame) -> None:
        footer_frame = ttk.Frame(parent)
        footer_frame.pack(side="bottom", fill="x", pady=(6, 0))

        self.status_lbl = ttk.Label(
            footer_frame,
            text="Siap",
            font=FONT_MUTED,
            foreground="#666666",
        )
        self.status_lbl.pack(side="left")

        btn_box = ttk.Frame(footer_frame)
        btn_box.pack(side="right")

        self.btn_close = ttk.Button(
            btn_box,
            text="Tutup (Esc)",
            style="Action.TButton",
            command=self._on_close,
        )
        self.btn_close.pack(side="left", padx=(0, 6))

        self.btn_export_img = ttk.Button(
            btn_box,
            text="📸 Unduh Gambar (JPG)",
            style="Action.TButton",
            command=self._export_as_image,
        )
        self.btn_export_img.pack(side="left", padx=(0, 6))

        self.btn_export_excel = ttk.Button(
            btn_box,
            text="📊 Ekspor Analisis (Excel)",
            style="Action.TButton",
            command=self._export_as_excel,
        )
        self.btn_export_excel.pack(side="left")

    # --------------------------------------------------------------------------
    # Asynchronous Data Fetching & Rendering
    # --------------------------------------------------------------------------
    def _refresh_data(self) -> None:
        if self._is_loading:
            return

        self._is_loading = True
        self._req_counter += 1
        current_token = self._req_counter

        # Disable interactive controls while loading
        self._set_controls_state("disabled")

        # Show loading frame, hide content
        self.content_frame.pack_forget()
        self.loading_frame.pack(fill="both", expand=True)
        self.prog_bar.start(12)

        # Detect in-memory test database vs file-based database
        is_memory_db = False
        if self.conn is not None:
            try:
                row = self.conn.execute("PRAGMA database_list;").fetchone()
                if row and (not row[2] or row[2] == ""):
                    is_memory_db = True
            except Exception:
                pass

        cat = self.active_category
        year = self.selected_year
        month = self.selected_month

        def _worker() -> None:
            worker_conn = None
            try:
                if is_memory_db:
                    worker_conn = self.conn
                else:
                    worker_conn = get_connection()
                svc = DashboardService(conn=worker_conn)
                res_data = svc.get_dashboard_data(cat, year, month)
                self._queue.put(("data", current_token, res_data))
            except Exception as exc:
                self._queue.put(("error", current_token, str(exc)))
            finally:
                if not is_memory_db and worker_conn is not None:
                    try:
                        worker_conn.close()
                    except Exception:
                        pass

        threading.Thread(target=_worker, daemon=True).start()
        self.after(30, self._poll_queue)

    def _poll_queue(self) -> None:
        try:
            while True:
                msg = self._queue.get_nowait()
                tag, token, payload = msg
                if token == self._req_counter:
                    if tag == "data":
                        self._apply_data(payload)
                        return
                    elif tag == "error":
                        self._apply_error(payload)
                        return
        except queue.Empty:
            pass

        if self._is_loading and self.winfo_exists():
            self.after(30, self._poll_queue)

    def _apply_error(self, error_msg: str) -> None:
        if not self.winfo_exists():
            return
        self._is_loading = False
        self.prog_bar.stop()
        self.loading_frame.pack_forget()
        self.content_frame.pack(fill="both", expand=True)
        self._set_controls_state("normal")
        self.status_lbl.config(text=f"Gagal memuat data: {error_msg}")
        try:
            messagebox.showerror("Gagal Memuat Data", f"Terjadi kesalahan saat memuat dashboard:\n{error_msg}", parent=self)
        except Exception:
            pass

    def _apply_data(self, data: Dict[str, Any]) -> None:
        if not self.winfo_exists():
            return

        self._is_loading = False
        self.prog_bar.stop()
        self.loading_frame.pack_forget()
        self.content_frame.pack(fill="both", expand=True)
        self._set_controls_state("normal")

        assert data is not None

        # 1. Update KPI Cards
        kpis = data["kpis"]
        is_annual = data.get("is_annual", False)
        period_label = data.get("period_label", "")

        self.kpi_labels["total_skus"]["val"].config(text=f"{kpis['total_skus']} Item")
        self.kpi_labels["critical_items"]["val"].config(text=f"{kpis['critical_items']} Item")
        self.kpi_labels["dead_stock"]["val"].config(text=f"{kpis['dead_stock']} Item")
        self.kpi_labels["total_out_period"]["val"].config(text=f"{format_number_id(kpis['total_out_period'])} Unit")

        if is_annual:
            self.kpi_cards["total_out_period"].config(text=f"  Total Keluar Tahun Ini  ")
            self.kpi_labels["total_out_period"]["sub"].config(text=f"Akumulasi {period_label}")
        else:
            self.kpi_cards["total_out_period"].config(text=f"  Total Keluar Periode Ini  ")
            self.kpi_labels["total_out_period"]["sub"].config(text=f"Volume keluar {period_label}")

        # 2. Render Visual Panes (3 Panes for Finished Goods, 2 Panes for Raw Material)
        is_fg = (self.active_category == "FINISHED_GOODS")
        if is_fg:
            self.visual_container.columnconfigure(0, weight=1, uniform="vis")
            self.visual_container.columnconfigure(1, weight=1, uniform="vis")
            self.visual_container.columnconfigure(2, weight=1, uniform="vis")

            self.fast_moving_frame.grid(row=0, column=0, padx=(0, 4), sticky="nsew")
            self.keterangan_frame.grid(row=0, column=1, padx=(4, 4), sticky="nsew")
            self.dist_frame.grid(row=0, column=2, padx=(4, 0), sticky="nsew")

            self.fast_moving_frame.config(text="  🔥 Top 5 Fast-Moving Items  ")
            self.keterangan_frame.config(text="  👤 Top 5 Pelanggan / Mitra (Keterangan)  ")
            self.dist_frame.config(text="  📍 Top 5 Destinasi Pengiriman (Wilayah)  ")

            self._render_horizontal_bars(
                canvas=self.fast_moving_canvas,
                items=data.get("fast_moving", []),
                val_key="total_out",
                bar_color="#1b6ec2",
                empty_msg="Tidak ada barang keluar pada periode ini.",
            )
            self._render_horizontal_bars(
                canvas=self.keterangan_canvas,
                items=data.get("top_keterangan", []),
                val_key="total_qty",
                bar_color="#7c3aed",
                empty_msg="Tidak ada data pelanggan pada periode ini.",
            )
            self._render_horizontal_bars(
                canvas=self.dist_canvas,
                items=data.get("top_distribution", []),
                val_key="total_qty",
                bar_color="#0f766e",
                empty_msg="Tidak ada data distribusi pada periode ini.",
            )
        else:
            self.dist_frame.grid_forget()
            self.visual_container.columnconfigure(0, weight=1, uniform="vis")
            self.visual_container.columnconfigure(1, weight=1, uniform="vis")
            self.visual_container.columnconfigure(2, weight=0, uniform="")

            self.fast_moving_frame.grid(row=0, column=0, padx=(0, 6), sticky="nsew")
            self.keterangan_frame.grid(row=0, column=1, padx=(6, 0), sticky="nsew")

            self.fast_moving_frame.config(text="  🔥 Top 5 Fast-Moving Items (Bahan Baku)  ")
            self.keterangan_frame.config(text="  🏭 Top 5 Keperluan Pemakaian / Produksi (Keterangan)  ")

            self._render_horizontal_bars(
                canvas=self.fast_moving_canvas,
                items=data.get("fast_moving", []),
                val_key="total_out",
                bar_color="#1b6ec2",
                empty_msg="Tidak ada bahan keluar pada periode ini.",
            )
            self._render_horizontal_bars(
                canvas=self.keterangan_canvas,
                items=data.get("top_keterangan", []),
                val_key="total_qty",
                bar_color="#d97706",
                empty_msg="Tidak ada data pemakaian pada periode ini.",
            )

        # 3. Populate Attention Items Table
        self.tree.delete(*self.tree.get_children())
        att_items = data.get("attention_items", [])
        if not att_items:
            self.tree.insert(
                "",
                "end",
                values=("✅ Sehat", "-", "Semua item memiliki stok positif dan perputaran aktif", "-", "-", "-", "Kondisi inventaris normal"),
            )
        else:
            for item in att_items:
                status_code = item["status"]
                tag = "tag_minus" if status_code == "MINUS" else ("tag_habis" if status_code == "HABIS" else "tag_dead")

                if status_code == "MINUS":
                    desc = f"Stok minus {format_number_id(item['balance'])}! Cek mutasi masuk."
                elif status_code == "HABIS":
                    desc = "Stok habis (0). Perlu pengadaan/produksi."
                else:
                    days = item["days_inactive"]
                    days_str = f"{days} hari" if days is not None else "belum pernah keluar"
                    desc = f"Tidak ada pengeluaran ({days_str}). Modal tertahan."

                self.tree.insert(
                    "",
                    "end",
                    values=(
                        item["status_label"],
                        item["code"] or "-",
                        item["name"],
                        format_number_id(item["balance"]),
                        item["unit"] or "-",
                        item["last_out_date"],
                        desc,
                    ),
                    tags=(tag,),
                )

        # 4. Update Status Info
        now_str = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
        ms = data.get("query_time_ms", 0.0)
        sku_count = kpis["total_skus"]
        self.status_lbl.config(
            text=f"Diperbarui: {now_str} • Waktu agregasi: {ms:.1f} ms • {sku_count} SKU dianalisis ({period_label})"
        )

    def _render_horizontal_bars(
        self,
        canvas: tk.Canvas,
        items: List[Dict[str, Any]],
        val_key: str,
        bar_color: str,
        empty_msg: str,
    ) -> None:
        """Render lightweight horizontal bars on Tkinter canvas in <1ms."""
        canvas.delete("all")
        canvas.update_idletasks()
        w = max(240, canvas.winfo_width())
        h = max(120, canvas.winfo_height())

        if not items:
            canvas.create_text(
                w // 2,
                h // 2,
                text=empty_msg,
                font=FONT_BODY,
                fill="#888888",
            )
            return

        max_val = max(float(item[val_key]) for item in items)
        if max_val <= 0:
            max_val = 1.0

        bar_height = 14
        row_gap = 24
        start_y = 8
        left_label_x = 8

        # Dynamically scale label area and bar width
        bar_start_x = max(110, int(w * 0.40))
        bar_max_width = max(50, w - bar_start_x - 85)

        for idx, item in enumerate(items[:5]):
            val = float(item[val_key])
            y0 = start_y + idx * row_gap
            y1 = y0 + bar_height

            name = item.get("name") or item.get("label") or "-"
            max_char = max(10, int((bar_start_x - left_label_x) / 8.0))
            if len(name) > max_char:
                name = name[:max_char - 2] + ".."
            label_text = f"{idx + 1}. {name}"

            canvas.create_text(
                left_label_x,
                (y0 + y1) // 2,
                text=label_text,
                font=FONT_BODY,
                anchor="w",
                fill="#222222",
            )

            # Bar
            bar_w = max(4, int(bar_max_width * (val / max_val)))
            canvas.create_rectangle(
                bar_start_x,
                y0 + 1,
                bar_start_x + bar_w,
                y1 - 1,
                fill=bar_color,
                outline="",
            )

            # Value label
            unit = item.get("unit", "")
            unit_str = f" {unit}" if unit else ""
            val_text = f"{format_number_id(val)}{unit_str}"
            canvas.create_text(
                bar_start_x + bar_w + 5,
                (y0 + y1) // 2,
                text=val_text,
                font=FONT_BODY_BOLD,
                anchor="w",
                fill="#333333",
            )

    def _set_controls_state(self, state: str) -> None:
        """Enable or disable interactive filter controls."""
        self.cat_combo.config(state="readonly" if state == "normal" else "disabled")
        self.month_combo.config(state="readonly" if state == "normal" else "disabled")
        self.year_combo.config(state="normal" if state == "normal" else "disabled")
        self.btn_refresh.config(state=state)
        self.btn_export_img.config(state=state)
        if hasattr(self, "btn_export_excel"):
            self.btn_export_excel.config(state=state)

    def _export_as_image(self) -> None:
        """Capture the current dialog window and save as JPEG image."""
        try:
            from PIL import ImageGrab
        except ImportError:
            messagebox.showerror(
                "Pustaka Belum Terpasang",
                "Fitur unduh gambar membutuhkan pustaka Pillow (PIL).\nSilakan jalankan perintah:\npip install pillow",
                parent=self,
            )
            return

        cat_slug = "Produk_Jadi" if self.active_category == "FINISHED_GOODS" else "Bahan_Baku"
        period_slug = "Setahun" if self.selected_month == 0 else f"Bulan_{self.selected_month:02d}"
        time_slug = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"Dashboard_{cat_slug}_{period_slug}_{self.selected_year}_{time_slug}.jpg"

        file_path = filedialog.asksaveasfilename(
            parent=self,
            title="Simpan Tampilan Dashboard sebagai Gambar JPEG",
            initialfile=default_name,
            defaultextension=".jpg",
            filetypes=[
                ("Gambar JPEG", "*.jpg;*.jpeg"),
                ("Gambar PNG", "*.png"),
                ("Semua File", "*.*"),
            ],
        )

        if not file_path:
            return

        try:
            self.update_idletasks()
            self.update()

            # Coordinates of window
            x = self.winfo_rootx()
            y = self.winfo_rooty()
            w = self.winfo_width()
            h = self.winfo_height()

            # Capture using Pillow ImageGrab
            screenshot = ImageGrab.grab(bbox=(x, y, x + w, y + h), all_screens=True)

            # Convert RGBA to RGB for JPEG compatibility
            if file_path.lower().endswith((".jpg", ".jpeg")):
                screenshot = screenshot.convert("RGB")
                screenshot.save(file_path, "JPEG", quality=95)
            else:
                screenshot.save(file_path)

            self.status_lbl.config(text=f"Gambar tersimpan: {file_path}")
            msg = (
                f"Tampilan dashboard berhasil disimpan di:\n\n{file_path}\n\n"
                "Apakah Anda ingin langsung membuka folder lokasi file ini?"
            )
            open_folder = messagebox.askyesno(
                "Unduh Selesai",
                msg,
                icon="info",
                parent=self,
            )
            if open_folder:
                folder_path = os.path.dirname(os.path.abspath(file_path))
                try:
                    if sys.platform == "win32":
                        os.startfile(folder_path)
                    else:
                        subprocess.Popen(["xdg-open", folder_path])
                except Exception as ex:
                    messagebox.showwarning(
                        "Peringatan",
                        f"Tidak dapat membuka lokasi file secara otomatis: {ex}",
                        parent=self,
                    )
        except Exception as exc:
            messagebox.showerror(
                "Gagal Menyimpan Gambar",
                f"Terjadi kesalahan saat menyimpan gambar dashboard:\n{exc}",
                parent=self,
            )

    def _export_as_excel(self) -> None:
        """Export full analytics dataset to a multi-sheet styled Excel workbook."""
        if self._is_loading:
            return

        cat_slug = "Produk_Jadi" if self.active_category == "FINISHED_GOODS" else "Bahan_Baku"
        period_slug = "Setahun" if self.selected_month == 0 else f"Bulan_{self.selected_month:02d}"
        time_slug = datetime.now().strftime("%Y%m%d_%H%M%S")
        default_name = f"Analisis_{cat_slug}_{period_slug}_{self.selected_year}_{time_slug}.xlsx"

        file_path = filedialog.asksaveasfilename(
            parent=self,
            title="Simpan Laporan Analisis Lengkap ke Excel",
            initialfile=default_name,
            defaultextension=".xlsx",
            filetypes=[
                ("File Excel", "*.xlsx"),
                ("Semua File", "*.*"),
            ],
        )

        if not file_path:
            return

        self._set_controls_state("disabled")
        self.status_lbl.config(text="⏳ Menyiapkan data dan menyusun lembar Excel...")

        # Detect in-memory test database vs file-based database
        is_memory_db = False
        if self.conn is not None:
            try:
                row = self.conn.execute("PRAGMA database_list;").fetchone()
                if row and (not row[2] or row[2] == ""):
                    is_memory_db = True
            except Exception:
                pass

        cat = self.active_category
        year = self.selected_year
        month = self.selected_month

        excel_queue: queue.Queue = queue.Queue()

        def _on_success():
            self._set_controls_state("normal")
            self.status_lbl.config(text=f"Laporan Excel tersimpan: {file_path}")
            msg = (
                f"Ekspor Analisis Excel berhasil disimpan di:\n\n{file_path}\n\n"
                "File berisi lembar kerja:\n"
                "• Sheet 1: Ringkasan Eksekutif (KPI Snapshot)\n"
                "• Sheet 2: Peringkat Seluruh SKU Keluar\n"
                "• Sheet 3: Rekap Pelanggan / Keperluan Pemakaian\n"
                + ("• Sheet 4: Rekap Distribusi Wilayah\n" if cat == "FINISHED_GOODS" else "")
                + "• Sheet 5: Monitoring Kesehatan Inventaris (Kritis & Aman)\n\n"
                "Apakah Anda ingin langsung membuka file Excel ini?"
            )
            open_file = messagebox.askyesno(
                "Ekspor Selesai",
                msg,
                icon="info",
                parent=self,
            )
            if open_file:
                try:
                    if sys.platform == "win32":
                        os.startfile(file_path)
                    else:
                        subprocess.Popen(["xdg-open", file_path])
                except Exception as ex:
                    messagebox.showwarning(
                        "Peringatan",
                        f"Tidak dapat membuka file Excel secara otomatis: {ex}",
                        parent=self,
                    )

        def _on_error(err_msg: str):
            self._set_controls_state("normal")
            self.status_lbl.config(text=f"Gagal ekspor Excel: {err_msg}")
            messagebox.showerror(
                "Gagal Ekspor Excel",
                f"Terjadi kesalahan saat menyusun file Excel:\n{err_msg}",
                parent=self,
            )

        def _worker():
            worker_conn = None
            try:
                if is_memory_db:
                    worker_conn = self.conn
                else:
                    worker_conn = get_connection()

                svc = DashboardService(conn=worker_conn)
                export_data = svc.get_export_data(cat, year, month)

                from src.services.dashboard_export_service import DashboardExportService
                DashboardExportService.generate_excel(export_data, file_path)

                excel_queue.put(("success", None))
            except Exception as exc:
                excel_queue.put(("error", str(exc)))
            finally:
                if not is_memory_db and worker_conn is not None:
                    try:
                        worker_conn.close()
                    except Exception:
                        pass

        def _poll_excel():
            try:
                tag, val = excel_queue.get_nowait()
                if tag == "success":
                    _on_success()
                else:
                    _on_error(val)
                return
            except queue.Empty:
                pass

            if self.winfo_exists():
                self.after(50, _poll_excel)

        threading.Thread(target=_worker, daemon=True).start()
        self.after(50, _poll_excel)

    def _on_close(self) -> None:
        self.grab_release()
        self.destroy()
