"""Main application window for Stock Card desktop application.

Refined with searchAgent-style prominent searchbar and symmetrical 2-row headers.
"""

import math
import os
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from typing import Any, Dict, List, Optional

from src.config import get_app_data_dir, get_resource_path
from src.services.item_service import ItemService
from src.services.trans_service import TransactionService
from src.services.report_service import ReportService
from src.services.backup_service import backup_database
from src.db.profile_repo import get_active_profile
from src.services.sync_client import (
    AUTO_SYNC_TIMEOUT_SECONDS,
    MANUAL_SYNC_TIMEOUT_SECONDS,
    SyncClient,
    SyncClientError,
)
from src.services.sync_service import SyncService
from src.ui.server_dialog import ServerDialog
from src.ui.export_dialog import ExportDialog
from src.ui.helpers import (
    FONT_TITLE,
    FONT_SUBTITLE,
    FONT_BODY,
    FONT_BODY_BOLD,
    apply_custom_styles,
    format_date_id,
    format_number_id,
)
from src.ui.item_dialog import ItemDialog, confirm_delete_item
from src.ui.trans_dialog import (
    TransactionDialog,
    EditTransactionDialog,
    confirm_delete_transaction,
    confirm_delete_transactions,
)
from src.ui.bulk_trans_dialog import BulkTransactionDialog
from src.ui.bulk_history_dialog import BulkHistoryDialog

SEARCH_PLACEHOLDER = "🔍  Cari kode atau nama item..."


class MainWindow(ttk.Frame):
    """Main application dashboard containing item tabs, master list, and transactions."""

    def __init__(
        self,
        parent: tk.Tk,
        item_service: ItemService,
        trans_service: TransactionService,
        report_service: Optional[ReportService] = None,
    ):
        super().__init__(parent)
        self.parent = parent
        self.item_service = item_service
        self.trans_service = trans_service
        self.report_service = report_service or ReportService(conn=self.item_service._get_conn())

        # State
        self.active_tab: str = "FINISHED_GOODS"  # 'FINISHED_GOODS' or 'RAW_MATERIAL'
        self.selected_item_id: Optional[int] = None
        self.selected_item: Optional[Dict[str, Any]] = None
        self.items_cache: List[Dict[str, Any]] = []
        self._is_placeholder_active = False

        # Pagination State for Transactions Table
        self.trans_page_size: int = 100
        self.trans_current_page: int = 1
        self.trans_total_pages: int = 1
        self._all_item_trans: List[Dict[str, Any]] = []

        # Conscious Auto-Sync coordinator state (v5)
        self._sync_running: bool = False
        self._sync_followup_needed: bool = False
        self._sync_mode: str = "manual"
        self._sync_db_lock: threading.Lock = threading.Lock()
        self._saved_btn_states: Dict[str, str] = {}

        self._init_window()
        apply_custom_styles(self.parent)
        self._build_ui()
        self.reload_items()

    def _init_window(self) -> None:
        self.parent.title("Kartu Stok")
        self.parent.geometry("1180x680")
        self.parent.minsize(980, 560)
        self.pack(fill="both", expand=True)

        icon_file = get_resource_path("docs/app_icon.ico")
        if icon_file.exists():
            try:
                self.parent.iconbitmap(str(icon_file))
            except Exception:
                pass

        self.parent.protocol("WM_DELETE_WINDOW", self._on_window_close)

    def _build_ui(self) -> None:
        # ----------------------------------------------------------------------
        # 1. Top Application Bar (Branding & Segmented Tabs)
        # ----------------------------------------------------------------------
        top_bar = ttk.Frame(self, padding=(18, 14, 18, 10))
        top_bar.pack(fill="x")

        # Brand Title
        brand_frame = ttk.Frame(top_bar)
        brand_frame.pack(side="left")

        app_title = ttk.Label(brand_frame, text="Kartu Stok", font=FONT_TITLE)
        app_title.pack(side="left", anchor="w")

        app_subtitle = ttk.Label(
            brand_frame,
            text="  |  Pencatatan & Mutasi Barang",
            font=FONT_BODY,
            foreground="#666666",
        )
        app_subtitle.pack(side="left", anchor="w")

        # Segmented Tab Buttons (Clean, 10 pt bold/normal, distinct active state)
        tab_frame = ttk.Frame(top_bar)
        tab_frame.pack(side="right")

        self.btn_tab_finished = ttk.Button(
            tab_frame,
            text="● Produk Jadi",
            style="TabActive.TButton",
            command=lambda: self._switch_tab("FINISHED_GOODS"),
        )
        self.btn_tab_finished.pack(side="left", padx=(0, 4))

        self.btn_tab_raw = ttk.Button(
            tab_frame,
            text="Bahan Baku",
            style="TabInactive.TButton",
            command=lambda: self._switch_tab("RAW_MATERIAL"),
        )
        self.btn_tab_raw.pack(side="left")

        # Horizontal separator under top bar
        ttk.Separator(self, orient="horizontal").pack(fill="x", padx=16, pady=(0, 10))

        # ----------------------------------------------------------------------
        # 2. Main Workspace (PanedWindow: Left = Items, Right = Transactions)
        # ----------------------------------------------------------------------
        workspace = ttk.PanedWindow(self, orient="horizontal")
        workspace.pack(fill="both", expand=True, padx=16, pady=(0, 6))

        # 2A. Left Pane: Master Items Table & Actions (~38% width)
        left_pane = ttk.Frame(workspace, padding=(0, 0, 8, 0))
        workspace.add(left_pane, weight=2)
        self._build_left_pane(left_pane)

        # 2B. Right Pane: Transactions & Actions (~62% width)
        right_pane = ttk.Frame(workspace, padding=(8, 0, 0, 0))
        workspace.add(right_pane, weight=3)
        self._build_right_pane(right_pane)

        # Horizontal separator above bottom bar
        ttk.Separator(self, orient="horizontal").pack(fill="x", padx=16, pady=(6, 0))

        # ----------------------------------------------------------------------
        # 3. Bottom Action Bar & Status
        # ----------------------------------------------------------------------
        bottom_bar = ttk.Frame(self, padding=(18, 8, 18, 10))
        bottom_bar.pack(fill="x", side="bottom")
        self._build_bottom_bar(bottom_bar)

    def _build_left_pane(self, parent: ttk.Frame) -> None:
        # Header Container (Identical vertical metrics to right pane)
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill="x", pady=(0, 10))

        # Row 1: Prominent Search Entry (Exact height 34px, matching right action buttons)
        row1 = ttk.Frame(header_frame, height=34)
        row1.pack(fill="x")
        row1.pack_propagate(False)

        self.search_var = tk.StringVar(value="")
        self.search_var.trace_add("write", lambda *args: self._on_search_text_changed())

        self.search_entry = ttk.Entry(
            row1,
            textvariable=self.search_var,
            style="Search.TEntry",
            font=FONT_BODY,
        )
        self.search_entry.pack(fill="both", expand=True)

        # Bind focus events for intelligent placeholder
        self.search_entry.bind("<FocusIn>", self._on_search_focus_in)
        self.search_entry.bind("<FocusOut>", self._on_search_focus_out)
        self._apply_placeholder()

        # Row 2: Subtitle status directly under search bar (Exact height 20px)
        row2 = ttk.Frame(header_frame)
        row2.pack(fill="x", pady=(4, 2))

        self.left_sub_lbl = ttk.Label(
            row2,
            text="Kategori: Produk Jadi  •  Total: 0 item",
            font=FONT_BODY,
            foreground="#666666",
        )
        self.left_sub_lbl.pack(side="left", anchor="w")

        self._show_item_category_var = tk.BooleanVar(value=False)
        self._show_item_notes_var = tk.BooleanVar(value=False)

        self.left_filter_btn = ttk.Button(
            row2,
            text="▽",
            width=3,
            command=self._show_items_filter_menu,
        )
        self.left_filter_btn.pack(side="right", anchor="e")

        # Master Items Treeview Table
        tree_frame = ttk.Frame(parent)
        tree_frame.pack(fill="both", expand=True)

        columns = ("code", "name", "unit", "category", "notes", "balance")
        self.items_tree = ttk.Treeview(
            tree_frame,
            columns=columns,
            show="headings",
            selectmode="browse",
        )

        self.items_tree.heading("code", text="Kode", anchor="w")
        self.items_tree.heading("name", text="Nama Item", anchor="w")
        self.items_tree.heading("unit", text="Satuan", anchor="center")
        self.items_tree.heading("category", text="Kategori", anchor="w")
        self.items_tree.heading("notes", text="Catatan", anchor="w")
        self.items_tree.heading("balance", text="Sisa Stok", anchor="e")

        self.items_tree.column("code", width=75, minwidth=60, stretch=False)
        self.items_tree.column("name", width=160, minwidth=110, stretch=True)
        self.items_tree.column("unit", width=65, minwidth=50, stretch=False, anchor="center")
        self.items_tree.column("category", width=100, minwidth=75, stretch=True)
        self.items_tree.column("notes", width=120, minwidth=80, stretch=True)
        self.items_tree.column("balance", width=85, minwidth=70, stretch=False, anchor="e")

        self._apply_items_tree_columns()

        # Negative balance tag
        self.items_tree.tag_configure("negative", foreground="#D32F2F")

        # Scrollbars
        h_scroll = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.items_tree.xview)
        v_scroll = ttk.Scrollbar(tree_frame, orient="vertical", command=self.items_tree.yview)
        self.items_tree.configure(xscrollcommand=h_scroll.set, yscrollcommand=v_scroll.set)

        h_scroll.pack(side="bottom", fill="x")
        v_scroll.pack(side="right", fill="y")
        self.items_tree.pack(side="left", fill="both", expand=True)

        self.items_tree.bind("<<TreeviewSelect>>", self._on_item_selected)
        self.items_tree.bind("<Double-1>", lambda e: self._on_edit_item())

        # Action Buttons below Items table
        item_btn_frame = ttk.Frame(parent, padding=(0, 8, 0, 0))
        item_btn_frame.pack(fill="x")

        self.add_item_btn = ttk.Button(
            item_btn_frame,
            text="+ Tambah Item",
            style="Action.TButton",
            command=self._on_add_item,
        )
        self.add_item_btn.pack(side="left", padx=(0, 6))

        self.edit_item_btn = ttk.Button(
            item_btn_frame,
            text="✏ Ubah",
            style="Action.TButton",
            state="disabled",
            command=self._on_edit_item,
        )
        self.edit_item_btn.pack(side="left", padx=(0, 6))

        self.del_item_btn = ttk.Button(
            item_btn_frame,
            text="🗑 Hapus",
            style="Action.TButton",
            state="disabled",
            command=self._on_delete_item,
        )
        self.del_item_btn.pack(side="left")

    def _build_right_pane(self, parent: ttk.Frame) -> None:
        # Header Container (Identical vertical metrics to left pane)
        header_frame = ttk.Frame(parent)
        header_frame.pack(fill="x", pady=(0, 10))

        # Row 1: Item Title on left + Action Buttons on right (Exact height 34px)
        row1 = ttk.Frame(header_frame, height=34)
        row1.pack(fill="x")
        row1.pack_propagate(False)

        self.item_info_lbl = ttk.Label(
            row1,
            text="Riwayat Transaksi",
            font=FONT_SUBTITLE,
        )
        self.item_info_lbl.pack(side="left", anchor="w")

        action_btn_box = ttk.Frame(row1)
        action_btn_box.pack(side="right", fill="y", anchor="e")

        # Single transaction buttons (🟢 Masuk / 🔴 Keluar)
        self.btn_in = ttk.Button(
            action_btn_box,
            text="Masuk (1)",
            style="Action.TButton",
            state="disabled",
            command=self._on_record_in,
        )
        self.btn_in.pack(side="left", fill="y", padx=(0, 6))

        self.btn_out = ttk.Button(
            action_btn_box,
            text="Keluar (1)",
            style="Action.TButton",
            state="disabled",
            command=self._on_record_out,
        )
        self.btn_out.pack(side="left", fill="y", padx=(0, 8))

        # Visual separator between Single and Bulk transactions
        ttk.Separator(action_btn_box, orient="vertical").pack(side="left", fill="y", padx=(0, 8), pady=2)

        # Bulk transaction buttons
        ttk.Label(action_btn_box, text="Massal:", font=FONT_BODY_BOLD).pack(side="left", padx=(0, 6))

        self.btn_bulk_in = ttk.Button(
            action_btn_box,
            text="Masuk",
            style="Action.TButton",
            command=self._on_bulk_input_in,
        )
        self.btn_bulk_in.pack(side="left", fill="y", padx=(0, 6))

        self.btn_bulk_out = ttk.Button(
            action_btn_box,
            text="Keluar",
            style="Action.TButton",
            command=self._on_bulk_input_out,
        )
        self.btn_bulk_out.pack(side="left", fill="y", padx=(0, 6))

        self.btn_bulk_history = ttk.Button(
            action_btn_box,
            text="📜",
            width=3,
            style="Action.TButton",
            command=self._on_bulk_history,
        )
        self.btn_bulk_history.pack(side="left", fill="y")
        self._attach_tooltip(self.btn_bulk_history, "Riwayat Input Massal")

        # Compatibility alias for tests and legacy callers
        self.btn_bulk = self.btn_bulk_in

        # Row 2: Subtitle text matching left pane's subtitle baseline (Exact height 20px)
        row2 = ttk.Frame(header_frame)
        row2.pack(fill="x", pady=(4, 2))

        self.item_sub_lbl = ttk.Label(
            row2,
            text="Pilih item di sebelah kiri untuk melihat riwayat mutasi.",
            font=FONT_BODY,
            foreground="#666666",
        )
        self.item_sub_lbl.pack(side="left", anchor="w")

        self._filter_in_var = tk.BooleanVar(value=True)
        self._filter_out_var = tk.BooleanVar(value=True)
        self._show_unit_price_var = tk.BooleanVar(value=False)
        self._show_total_price_var = tk.BooleanVar(value=False)

        self.filter_btn = ttk.Button(
            row2,
            text="▽",
            width=3,
            command=self._show_trans_filter_menu,
            state="disabled",
        )
        self.filter_btn.pack(side="right", anchor="e")

        # Transactions Treeview Table
        tree_frame = ttk.Frame(parent)
        tree_frame.pack(fill="both", expand=True)

        columns = ("date", "desc", "dist", "batch", "in", "out", "balance", "unit_price", "total_price", "notes")
        self.trans_tree = ttk.Treeview(
            tree_frame,
            columns=columns,
            show="headings",
            selectmode="extended",
        )

        self.trans_tree.heading("date", text="Tanggal", anchor="center")
        self.trans_tree.heading("desc", text="Keterangan", anchor="w")
        self.trans_tree.heading("dist", text="Distribusi", anchor="w")
        self.trans_tree.heading("batch", text="No. Batch", anchor="w")
        self.trans_tree.heading("in", text="Masuk", anchor="e")
        self.trans_tree.heading("out", text="Keluar", anchor="e")
        self.trans_tree.heading("balance", text="Sisa", anchor="e")
        self.trans_tree.heading("unit_price", text="Harga Satuan", anchor="e")
        self.trans_tree.heading("total_price", text="Total Harga", anchor="e")
        self.trans_tree.heading("notes", text="Catatan", anchor="w")

        self.trans_tree.column("date", width=85, minwidth=80, stretch=False, anchor="center")
        self.trans_tree.column("desc", width=130, minwidth=95, stretch=True)
        self.trans_tree.column("dist", width=95, minwidth=75, stretch=True)
        self.trans_tree.column("batch", width=78, minwidth=72, stretch=False)
        self.trans_tree.column("in", width=65, minwidth=55, stretch=False, anchor="e")
        self.trans_tree.column("out", width=65, minwidth=55, stretch=False, anchor="e")
        self.trans_tree.column("balance", width=70, minwidth=60, stretch=False, anchor="e")
        self.trans_tree.column("unit_price", width=95, minwidth=90, stretch=False, anchor="e")
        self.trans_tree.column("total_price", width=95, minwidth=90, stretch=False, anchor="e")
        self.trans_tree.column("notes", width=100, minwidth=75, stretch=True)

        self._apply_trans_tree_columns()

        self.trans_tree.tag_configure("negative", foreground="#D32F2F")

        # Scrollbars
        h_scroll = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.trans_tree.xview)
        v_scroll = ttk.Scrollbar(tree_frame, orient="vertical", command=self.trans_tree.yview)
        self.trans_tree.configure(xscrollcommand=h_scroll.set, yscrollcommand=v_scroll.set)

        h_scroll.pack(side="bottom", fill="x")
        v_scroll.pack(side="right", fill="y")
        self.trans_tree.pack(side="left", fill="both", expand=True)

        self.trans_tree.bind("<<TreeviewSelect>>", self._on_trans_selected)
        self.trans_tree.bind("<Double-1>", lambda e: self._on_edit_trans())
        self.trans_tree.bind("<Control-a>", self._on_select_all_trans)
        self.trans_tree.bind("<Control-A>", self._on_select_all_trans)
        self.trans_tree.bind("<Delete>", self._on_tree_delete_key)

        # Action Buttons below Transactions table
        trans_btn_frame = ttk.Frame(parent, padding=(0, 8, 0, 0))
        trans_btn_frame.pack(fill="x")

        self.edit_trans_btn = ttk.Button(
            trans_btn_frame,
            text="✏ Ubah Transaksi",
            style="Action.TButton",
            state="disabled",
            command=self._on_edit_trans,
        )
        self.edit_trans_btn.pack(side="left", padx=(0, 6))

        self.del_trans_btn = ttk.Button(
            trans_btn_frame,
            text="🗑 Hapus Transaksi",
            style="Action.TButton",
            state="disabled",
            command=self._on_delete_trans,
        )
        self.del_trans_btn.pack(side="left", padx=(0, 6))

        self.btn_select_all = ttk.Button(
            trans_btn_frame,
            text="Pilih Semua",
            style="Action.TButton",
            state="disabled",
            command=self._on_select_all_trans,
        )
        self.btn_select_all.pack(side="left")

        # Right side: Pagination controls (exact same height and style as action buttons)
        self.page_frame = ttk.Frame(trans_btn_frame)
        self.page_frame.pack(side="right")

        self.btn_page_first = ttk.Button(
            self.page_frame,
            text="<<",
            width=3,
            style="Action.TButton",
            state="disabled",
            command=self._on_trans_first_page,
        )
        self.btn_page_first.pack(side="left", padx=(0, 2))

        self.btn_page_prev = ttk.Button(
            self.page_frame,
            text="<",
            width=3,
            style="Action.TButton",
            state="disabled",
            command=self._on_trans_prev_page,
        )
        self.btn_page_prev.pack(side="left", padx=(0, 4))

        self.page_indicator_lbl = ttk.Label(
            self.page_frame,
            text="1 / 1",
            font=FONT_BODY,
            anchor="center",
            width=8,
        )
        self.page_indicator_lbl.pack(side="left", padx=(0, 4))

        self.btn_page_next = ttk.Button(
            self.page_frame,
            text=">",
            width=3,
            style="Action.TButton",
            state="disabled",
            command=self._on_trans_next_page,
        )
        self.btn_page_next.pack(side="left", padx=(0, 2))

        self.btn_page_last = ttk.Button(
            self.page_frame,
            text=">>",
            width=3,
            style="Action.TButton",
            state="disabled",
            command=self._on_trans_last_page,
        )
        self.btn_page_last.pack(side="left")

    def _build_bottom_bar(self, parent: ttk.Frame) -> None:
        self.btn_server = ttk.Button(
            parent,
            text="🌐",
            width=3,
            style="Action.TButton",
            command=self._on_server_click,
        )
        self.btn_server.pack(side="left", padx=(0, 6))
        self._attach_tooltip(self.btn_server, "Pengaturan Koneksi Server")

        self.btn_sync = ttk.Button(
            parent,
            text="🔄",
            width=3,
            style="Action.TButton",
            command=self._on_sync_click,
        )
        self.btn_sync.pack(side="left", padx=(0, 8))
        self._attach_tooltip(self.btn_sync, "Sinkronisasi Data")

        self.status_lbl = ttk.Label(parent, text="Siap", font=FONT_BODY, foreground="#666666")
        self.status_lbl.pack(side="left")

        self.sync_progress = ttk.Progressbar(
            parent,
            orient="horizontal",
            length=130,
            mode="determinate",
            maximum=100,
        )
        self.sync_progress.pack(side="left", padx=(10, 0))

        # Right side system tools (Clean, 10 pt buttons)
        sys_btn_box = ttk.Frame(parent)
        sys_btn_box.pack(side="right")

        self.btn_dashboard = ttk.Button(
            sys_btn_box,
            text="📊 Dashboard Analisis",
            style="Action.TButton",
            command=self._on_dashboard_click,
        )
        self.btn_dashboard.pack(side="left", padx=(0, 6))

        folder_btn = ttk.Button(
            sys_btn_box,
            text="📂 Buka Folder Data",
            style="Action.TButton",
            command=self._open_data_folder,
        )
        folder_btn.pack(side="left", padx=(0, 6))

        export_btn = ttk.Button(
            sys_btn_box,
            text="📊 Cetak / Ekspor Kartu Stok",
            style="Action.TButton",
            command=self._on_export_click,
        )
        export_btn.pack(side="left", padx=(0, 6))

        backup_btn = ttk.Button(
            sys_btn_box,
            text="💾",
            width=3,
            style="Action.TButton",
            command=self._on_backup_click,
        )
        backup_btn.pack(side="left")
        self._attach_tooltip(backup_btn, "Backup Database")
        self._update_sync_status_label()

    # --------------------------------------------------------------------------
    # Search Placeholder Handling
    # --------------------------------------------------------------------------
    def _apply_placeholder(self) -> None:
        if not self.search_var.get().strip():
            self._is_placeholder_active = True
            self.search_entry.delete(0, tk.END)
            self.search_entry.insert(0, SEARCH_PLACEHOLDER)
            self.search_entry.config(foreground="#888888")

    def _on_search_focus_in(self, event=None) -> None:
        if self._is_placeholder_active or self.search_entry.get() == SEARCH_PLACEHOLDER:
            self._is_placeholder_active = False
            self.search_entry.delete(0, tk.END)
            self.search_entry.config(foreground="#000000")

    def _on_search_focus_out(self, event=None) -> None:
        if not self.search_entry.get().strip():
            self._apply_placeholder()

    def _on_search_text_changed(self) -> None:
        raw = self.search_var.get().strip()
        if raw != SEARCH_PLACEHOLDER:
            self.search_entry.config(foreground="#000000")
            self._is_placeholder_active = False
            self.reload_items()

    def _get_clean_search_query(self) -> str:
        raw = self.search_var.get().strip() if hasattr(self, "search_var") else ""
        if raw == SEARCH_PLACEHOLDER or self._is_placeholder_active:
            return ""
        return raw

    # --------------------------------------------------------------------------
    # Tab Switching & Reloading Data
    # --------------------------------------------------------------------------
    def _switch_tab(self, tab_type: str) -> None:
        if self.active_tab == tab_type:
            return
        self.active_tab = tab_type
        self.selected_item_id = None
        self.selected_item = None
        self.search_var.set("")
        self._apply_placeholder()

        # Update Tab Button styles and transaction table heading
        if tab_type == "FINISHED_GOODS":
            self.btn_tab_finished.config(style="TabActive.TButton", text="● Produk Jadi")
            self.btn_tab_raw.config(style="TabInactive.TButton", text="Bahan Baku")
            self.trans_tree.heading("dist", text="Distribusi")
        else:
            self.btn_tab_finished.config(style="TabInactive.TButton", text="Produk Jadi")
            self.btn_tab_raw.config(style="TabActive.TButton", text="● Bahan Baku")
            self.trans_tree.heading("dist", text="Exp")

        self.reload_items()
        self._clear_transactions()

    def reload_items(self, select_id: Optional[int] = None) -> None:
        """Fetch items of active tab and populate left Treeview."""
        query = self._get_clean_search_query()
        self.items_cache = self.item_service.get_items(self.active_tab, search_query=query)

        # Clear existing rows
        for row in self.items_tree.get_children():
            self.items_tree.delete(row)

        target_row_id = None
        for it in self.items_cache:
            bal = it.get("current_balance", 0.0)
            tag = "negative" if bal < 0 else ""
            item_iid = str(it["id"])

            self.items_tree.insert(
                "",
                "end",
                iid=item_iid,
                values=(
                    it.get("code") or "-",
                    it["name"],
                    it.get("unit") or "-",
                    it.get("category") or "-",
                    it.get("notes") or "-",
                    format_number_id(bal),
                ),
                tags=(tag,) if tag else (),
            )

            if select_id and it["id"] == select_id:
                target_row_id = item_iid
            elif self.selected_item_id and it["id"] == self.selected_item_id:
                target_row_id = item_iid

        # Update Subtitle under Search Bar
        tab_name = "Produk Jadi" if self.active_tab == "FINISHED_GOODS" else "Bahan Baku"
        count_text = f"Kategori: {tab_name}   •   Total: {len(self.items_cache)} item"
        if query:
            count_text += f" (hasil: '{query}')"
        self.left_sub_lbl.config(text=count_text)

        # Update Bulk Input Button state (active if category has at least 1 item)
        all_cat_items = self.item_service.list_items_by_type(self.active_tab)
        bulk_state = "normal" if all_cat_items else "disabled"
        if hasattr(self, "btn_bulk_in"):
            self.btn_bulk_in.config(state=bulk_state)
        if hasattr(self, "btn_bulk_out"):
            self.btn_bulk_out.config(state=bulk_state)
        if hasattr(self, "btn_bulk"):
            self.btn_bulk.config(state=bulk_state)

        # Select target row if applicable
        if target_row_id and self.items_tree.exists(target_row_id):
            self.items_tree.selection_set(target_row_id)
            self.items_tree.see(target_row_id)
            self._load_item_details(int(target_row_id))
        else:
            self._disable_item_actions()

    def _on_item_selected(self, event=None) -> None:
        selected = self.items_tree.selection()
        if not selected:
            self._disable_item_actions()
            return

        item_id = int(selected[0])
        self._load_item_details(item_id)

    def _load_item_details(self, item_id: int) -> None:
        is_new_item = self.selected_item_id != item_id
        self.selected_item_id = item_id
        self.selected_item = self.item_service.get_item(item_id)
        if not self.selected_item:
            self._disable_item_actions()
            return

        # Enable item and transaction buttons
        self.edit_item_btn.config(state="normal")
        self.del_item_btn.config(state="normal")
        self.btn_in.config(state="normal")
        self.filter_btn.config(state="normal")
        self.btn_out.config(state="normal")

        # Update Right Header Title
        self.item_info_lbl.config(text=self.selected_item["name"])

        # Reload transactions (jump to last page if new item selected)
        self.reload_transactions(reset_to_last=is_new_item)

    def _disable_item_actions(self) -> None:
        self.selected_item_id = None
        self.selected_item = None
        self.edit_item_btn.config(state="disabled")
        self.del_item_btn.config(state="disabled")
        self.btn_in.config(state="disabled")
        self.filter_btn.config(state="disabled")
        self.btn_out.config(state="disabled")
        self.item_info_lbl.config(text="Riwayat Transaksi")
        self.item_sub_lbl.config(text="Pilih item di sebelah kiri untuk melihat riwayat mutasi.")
        if self.active_tab == "RAW_MATERIAL":
            self.trans_tree.heading("dist", text="Exp")
        else:
            self.trans_tree.heading("dist", text="Distribusi")
        self._all_item_trans = []
        self.trans_current_page = 1
        self.trans_total_pages = 1
        self._clear_transactions()
        self._update_pagination_ui()

    def _clear_transactions(self) -> None:
        for row in self.trans_tree.get_children():
            self.trans_tree.delete(row)
        self.edit_trans_btn.config(state="disabled")
        self.del_trans_btn.config(state="disabled", text="🗑 Hapus Transaksi")
        if hasattr(self, "btn_select_all"):
            self.btn_select_all.config(state="disabled", text="Pilih Semua")

    def reload_transactions(self, reset_to_last: bool = False) -> None:
        """Fetch all transactions with running balances and update pagination."""
        if not self.selected_item_id or not self.selected_item:
            self._disable_item_actions()
            return

        is_raw = self.selected_item.get("type") == "RAW_MATERIAL"
        self._apply_trans_tree_columns()

        # Update dynamic column heading: Distribusi for Finished Goods, Exp for Raw Material
        if is_raw:
            self.trans_tree.heading("dist", text="Exp")
        else:
            self.trans_tree.heading("dist", text="Distribusi")

        all_trans = self.trans_service.get_all_with_running_balance(self.selected_item_id)
        show_in = self._filter_in_var.get()
        show_out = self._filter_out_var.get()
        self._all_item_trans = [
            tr for tr in all_trans
            if (show_in and float(tr["in_qty"]) > 0) or (show_out and float(tr["out_qty"]) > 0)
        ]
        total_count = len(self._all_item_trans)
        self.trans_total_pages = max(1, math.ceil(total_count / self.trans_page_size))

        if reset_to_last:
            self.trans_current_page = self.trans_total_pages
        else:
            self.trans_current_page = min(max(1, self.trans_current_page), self.trans_total_pages)

        # Update header subtitle with Total Mutasi
        unit_str = self.selected_item.get("unit") or ""
        code_str = f"Kode: {self.selected_item['code']}" if self.selected_item.get("code") else "Tanpa Kode"
        bal_str = format_number_id(self.selected_item.get("current_balance", 0.0))
        self.item_sub_lbl.config(
            text=f"{code_str}   •   Sisa Stok: {bal_str} {unit_str}   •   Total Mutasi: {format_number_id(total_count)} data"
        )

        self._render_trans_page()

    def _render_trans_page(self) -> None:
        """Render transactions slice corresponding to trans_current_page into treeview."""
        self._clear_transactions()
        if not self.selected_item_id or not self.selected_item:
            self._update_pagination_ui()
            return

        is_raw = self.selected_item.get("type") == "RAW_MATERIAL"
        self._apply_trans_tree_columns()

        start_idx = (self.trans_current_page - 1) * self.trans_page_size
        end_idx = start_idx + self.trans_page_size
        page_trans = self._all_item_trans[start_idx:end_idx]

        for tr in page_trans:
            in_val = float(tr["in_qty"])
            out_val = float(tr["out_qty"])
            bal_val = float(tr.get("balance", 0.0))

            in_display = format_number_id(in_val) if in_val > 0 else "-"
            out_display = format_number_id(out_val) if out_val > 0 else "-"
            bal_display = format_number_id(bal_val)
            tag = "negative" if bal_val < 0 else ""

            # Use exp for raw materials, distribution for finished goods
            dist_or_exp_val = tr.get("exp") if is_raw else tr.get("distribution")
            dist_or_exp_display = dist_or_exp_val or "-"

            u_price = float(tr.get("unit_price") or 0.0)
            t_price = float(tr.get("total_price") or 0.0)
            u_price_display = format_number_id(u_price) if u_price > 0 else "0"
            t_price_display = format_number_id(t_price) if t_price > 0 else "0"

            self.trans_tree.insert(
                "",
                "end",
                iid=str(tr["id"]),
                values=(
                    format_date_id(tr["date"]),
                    tr["description"],
                    dist_or_exp_display,
                    tr.get("batch_no") or "-",
                    in_display,
                    out_display,
                    bal_display,
                    u_price_display,
                    t_price_display,
                    tr.get("notes") or "-",
                ),
                tags=(tag,) if tag else (),
            )

        self._update_pagination_ui()
        self._on_trans_selected()

    def _show_items_filter_menu(self, _event=None) -> None:
        """Show native popup menu for toggling Kategori and Catatan columns on items table."""
        menu = tk.Menu(self, tearoff=0)
        menu.add_checkbutton(
            label="Kategori",
            variable=self._show_item_category_var,
            command=self._apply_items_tree_columns,
        )
        menu.add_checkbutton(
            label="Catatan",
            variable=self._show_item_notes_var,
            command=self._apply_items_tree_columns,
        )
        x = self.left_filter_btn.winfo_rootx()
        y = self.left_filter_btn.winfo_rooty() + self.left_filter_btn.winfo_height()
        menu.tk_popup(x, y)

    def _apply_items_tree_columns(self) -> None:
        """Update visible columns on items_tree and filter indicator."""
        show_cat = self._show_item_category_var.get()
        show_notes = self._show_item_notes_var.get()
        cols = []
        if show_cat:
            cols.append("category")
        cols.extend(["code", "name", "unit", "balance"])
        if show_notes:
            cols.append("notes")
        self.items_tree["displaycolumns"] = tuple(cols)

        is_modified = show_cat or show_notes
        self.left_filter_btn.config(text="▽•" if is_modified else "▽")

    def _show_trans_filter_menu(self, _event=None) -> None:
        """Show native popup menu for filtering Masuk/Keluar and toggling price columns."""
        menu = tk.Menu(self, tearoff=0)
        menu.add_checkbutton(
            label="Masuk",
            variable=self._filter_in_var,
            command=lambda: self._on_filter_toggled("in"),
        )
        menu.add_checkbutton(
            label="Keluar",
            variable=self._filter_out_var,
            command=lambda: self._on_filter_toggled("out"),
        )
        is_raw = (self.selected_item or {}).get("type") == "RAW_MATERIAL"
        if is_raw:
            menu.add_separator()
            menu.add_checkbutton(
                label="Harga Satuan",
                variable=self._show_unit_price_var,
                command=self._apply_trans_tree_columns,
            )
            menu.add_checkbutton(
                label="Total Harga",
                variable=self._show_total_price_var,
                command=self._apply_trans_tree_columns,
            )
        x = self.filter_btn.winfo_rootx()
        y = self.filter_btn.winfo_rooty() + self.filter_btn.winfo_height()
        menu.tk_popup(x, y)

    def _on_filter_toggled(self, changed: str) -> None:
        """Ensure at least one of Masuk/Keluar remains active, then refresh table."""
        if not self._filter_in_var.get() and not self._filter_out_var.get():
            if changed == "in":
                self._filter_out_var.set(True)
            else:
                self._filter_in_var.set(True)
        self._apply_trans_tree_columns()
        self.reload_transactions(reset_to_last=False)

    def _apply_trans_tree_columns(self) -> None:
        """Update visible columns (hiding Sisa when filtered to one type) and filter indicator."""
        in_on = self._filter_in_var.get()
        out_on = self._filter_out_var.get()
        is_raw = (self.selected_item or {}).get("type") == "RAW_MATERIAL"
        show_up = is_raw and self._show_unit_price_var.get()
        show_tp = is_raw and self._show_total_price_var.get()

        cols = ["date", "desc", "dist", "batch"]
        if in_on:
            cols.append("in")
        if out_on:
            cols.append("out")
        if in_on and out_on:
            cols.append("balance")
        if show_up:
            cols.append("unit_price")
        if show_tp:
            cols.append("total_price")
        cols.append("notes")
        self.trans_tree["displaycolumns"] = tuple(cols)

        is_modified = (not in_on) or (not out_on) or show_up or show_tp
        self.filter_btn.config(text="▽•" if is_modified else "▽")

    def _update_pagination_ui(self) -> None:
        """Update pagination button states and page indicator label."""
        total_items = len(self._all_item_trans)
        if total_items == 0 or not self.selected_item_id:
            self.page_indicator_lbl.config(text="1 / 1")
            self.btn_page_first.config(state="disabled")
            self.btn_page_prev.config(state="disabled")
            self.btn_page_next.config(state="disabled")
            self.btn_page_last.config(state="disabled")
            return

        self.page_indicator_lbl.config(text=f"{self.trans_current_page} / {self.trans_total_pages}")
        self.btn_page_first.config(state="normal" if self.trans_current_page > 1 else "disabled")
        self.btn_page_prev.config(state="normal" if self.trans_current_page > 1 else "disabled")
        self.btn_page_next.config(state="normal" if self.trans_current_page < self.trans_total_pages else "disabled")
        self.btn_page_last.config(state="normal" if self.trans_current_page < self.trans_total_pages else "disabled")

    def _on_trans_first_page(self) -> None:
        if self.trans_current_page > 1:
            self.trans_current_page = 1
            self._render_trans_page()

    def _on_trans_prev_page(self) -> None:
        if self.trans_current_page > 1:
            self.trans_current_page -= 1
            self._render_trans_page()

    def _on_trans_next_page(self) -> None:
        if self.trans_current_page < self.trans_total_pages:
            self.trans_current_page += 1
            self._render_trans_page()

    def _on_trans_last_page(self) -> None:
        if self.trans_current_page < self.trans_total_pages:
            self.trans_current_page = self.trans_total_pages
            self._render_trans_page()

    def _on_trans_selected(self, event=None) -> None:
        selected = self.trans_tree.selection()
        count = len(selected)
        total_in_page = len(self.trans_tree.get_children())

        if count == 0:
            self.edit_trans_btn.config(state="disabled")
            self.del_trans_btn.config(state="disabled", text="🗑 Hapus Transaksi")
        elif count == 1:
            self.edit_trans_btn.config(state="normal")
            self.del_trans_btn.config(state="normal", text="🗑 Hapus Transaksi")
            tr_info = self.trans_service.get_transaction(int(selected[0]))
            if tr_info and not self._sync_running:
                tags: List[str] = []
                if tr_info.get("bulk_group_uuid"):
                    tags.append("Massal")
                if tr_info.get("created_by_username"):
                    tags.append(f"Oleh: {tr_info['created_by_username']}")
                if tags:
                    self.status_lbl.config(text=" • ".join(tags))
        else:
            self.edit_trans_btn.config(state="disabled")
            self.del_trans_btn.config(state="normal", text=f"🗑 Hapus ({count} Transaksi)")

        if hasattr(self, "btn_select_all"):
            if total_in_page > 0:
                self.btn_select_all.config(state="normal")
                if count == total_in_page:
                    self.btn_select_all.config(text="Batal Pilih")
                else:
                    self.btn_select_all.config(text="Pilih Semua")
            else:
                self.btn_select_all.config(state="disabled", text="Pilih Semua")

    def _on_select_all_trans(self, event=None) -> Optional[str]:
        """Toggle select all / deselect all for transactions visible on current page."""
        children = self.trans_tree.get_children()
        if not children:
            return None
        selected = self.trans_tree.selection()
        if len(selected) == len(children):
            self.trans_tree.selection_set(())
        else:
            self.trans_tree.selection_set(children)
        self._on_trans_selected()
        return "break"

    def _on_tree_delete_key(self, event=None) -> Optional[str]:
        if self.trans_tree.selection():
            self._on_delete_trans()
            return "break"
        return None

    # --------------------------------------------------------------------------
    # Master Item Actions (Add, Edit, Delete)
    # --------------------------------------------------------------------------
    def _on_add_item(self) -> None:
        def _after(new_it: Dict[str, Any]) -> None:
            self.reload_items(select_id=new_it["id"])
            self._trigger_auto_sync_if_enabled()

        ItemDialog(
            parent=self.parent,
            item_service=self.item_service,
            item_type=self.active_tab,
            on_success=_after,
        )

    def _on_edit_item(self) -> None:
        if not self.selected_item:
            return

        def _after(updated_it: Dict[str, Any]) -> None:
            self.reload_items(select_id=updated_it["id"])
            self._trigger_auto_sync_if_enabled()

        ItemDialog(
            parent=self.parent,
            item_service=self.item_service,
            item_type=self.active_tab,
            item_data=self.selected_item,
            on_success=_after,
        )

    def _on_delete_item(self) -> None:
        if not self.selected_item_id:
            return

        def _after() -> None:
            self.reload_items()
            self._trigger_auto_sync_if_enabled()

        confirm_delete_item(
            parent=self.parent,
            item_service=self.item_service,
            item_id=self.selected_item_id,
            on_deleted=_after,
        )

    # --------------------------------------------------------------------------
    # Transactions Actions (Record In, Record Out, Edit, Delete)
    # --------------------------------------------------------------------------
    def _on_record_in(self) -> None:
        if not self.selected_item:
            return
        TransactionDialog(
            parent=self.parent,
            trans_service=self.trans_service,
            item=self.selected_item,
            trans_type="IN",
            on_success=lambda tid: self._after_trans_change(),
        )

    def _on_record_out(self) -> None:
        if not self.selected_item:
            return
        TransactionDialog(
            parent=self.parent,
            trans_service=self.trans_service,
            item=self.selected_item,
            trans_type="OUT",
            on_success=lambda tid: self._after_trans_change(),
        )

    def _on_bulk_input_in(self) -> None:
        self._on_bulk_input(trans_type="IN")

    def _on_bulk_input_out(self) -> None:
        self._on_bulk_input(trans_type="OUT")

    def _on_bulk_history(self) -> None:
        BulkHistoryDialog(
            parent=self.parent,
            trans_service=self.trans_service,
            item_type=self.active_tab,
            on_changed=self._after_trans_change,
        )

    def _on_bulk_input(self, trans_type: str = "IN") -> None:
        all_items = self.item_service.list_items_by_type(self.active_tab)
        if not all_items:
            cat_label = "Produk Jadi" if self.active_tab == "FINISHED_GOODS" else "Bahan Baku"
            messagebox.showwarning(
                "Tidak Ada Item",
                f"Belum ada item {cat_label} terdaftar. Silakan tambahkan item terlebih dahulu.",
                parent=self.parent,
            )
            return

        BulkTransactionDialog(
            parent=self.parent,
            trans_service=self.trans_service,
            category=self.active_tab,
            items=all_items,
            initial_type=trans_type,
            on_success=lambda created_ids: self._after_bulk_trans_change(created_ids),
        )

    def _after_bulk_trans_change(self, created_ids: List[int]) -> None:
        """Called after bulk transactions are successfully saved."""
        current_id = self.selected_item_id
        self.reload_items(select_id=current_id)
        self.status_lbl.config(
            text=f"Berhasil mencatat {len(created_ids)} transaksi massal.",
            foreground="#2E7D32",
        )
        self._trigger_auto_sync_if_enabled()

    def _on_edit_trans(self) -> None:
        selected = self.trans_tree.selection()
        if not selected or len(selected) != 1 or not self.selected_item:
            return
        trans_id = int(selected[0])
        trans_data = self.trans_service.get_transaction(trans_id)
        if not trans_data:
            messagebox.showwarning("Peringatan", "Data transaksi tidak ditemukan.", parent=self.parent)
            return

        if trans_data.get("sync_status") == "synced":
            ok = messagebox.askyesno(
                "Konfirmasi Edit Data Tersinkron",
                "Transaksi ini sudah tersinkron ke server.\n\n"
                "Yakin ingin mengubahnya? Perubahan akan ikut berlaku di perangkat lain saat Sync.",
                icon="warning",
                parent=self.parent,
            )
            if not ok:
                return

        EditTransactionDialog(
            parent=self.parent,
            trans_service=self.trans_service,
            item=self.selected_item,
            trans_data=trans_data,
            on_success=lambda tid: self._after_trans_change(),
        )

    def _on_delete_trans(self) -> None:
        selected = self.trans_tree.selection()
        if not selected:
            return
        trans_ids = [int(iid) for iid in selected]
        conn = self.item_service._get_conn()
        placeholders = ",".join("?" for _ in trans_ids)
        synced_count = conn.execute(
            f"SELECT COUNT(*) FROM transactions WHERE id IN ({placeholders}) AND sync_status = 'synced'",
            tuple(trans_ids),
        ).fetchone()[0]
        if synced_count > 0:
            ok = messagebox.askyesno(
                "Konfirmasi Hapus Data Tersinkron",
                f"Ada {synced_count} transaksi yang sudah tersinkron ke server.\n\n"
                "Yakin ingin menghapusnya? Perubahan akan ikut berlaku di perangkat lain saat Sync.",
                icon="warning",
                parent=self.parent,
            )
            if not ok:
                return

        confirm_delete_transactions(
            parent=self.parent,
            trans_service=self.trans_service,
            trans_ids=trans_ids,
            on_deleted=lambda: self._after_trans_change(),
        )

    def _after_trans_change(self) -> None:
        """Called whenever a transaction is added, edited, or deleted."""
        current_id = self.selected_item_id
        self.reload_items(select_id=current_id)
        self._update_sync_status_label()
        self._trigger_auto_sync_if_enabled()

    # --------------------------------------------------------------------------
    # Bottom System Bar Actions
    # --------------------------------------------------------------------------
    def _open_data_folder(self) -> None:
        folder_path = get_app_data_dir()
        try:
            if sys.platform == "win32":
                os.startfile(str(folder_path))
            else:
                subprocess.Popen(["xdg-open", str(folder_path)])
        except Exception as e:
            messagebox.showerror(
                "Gagal Membuka Folder",
                f"Lokasi folder: {folder_path}\nError: {e}",
                parent=self.parent,
            )

    def _on_dashboard_click(self) -> None:
        """Open the business analytics and inventory monitoring dashboard dialog."""
        from src.ui.dashboard_dialog import DashboardDialog

        DashboardDialog(
            parent=self.parent,
            active_category=self.active_tab,
        )

    def _on_export_click(self) -> None:
        ExportDialog(
            parent=self.parent,
            report_service=self.report_service,
            selected_item=self.selected_item,
            active_tab=self.active_tab,
        )

    def _on_backup_click(self) -> None:
        target_dir = filedialog.askdirectory(
            title="Pilih Folder Penyimpanan Backup Database",
            parent=self.parent,
        )
        if not target_dir:
            return

        try:
            conn = self.item_service._get_conn()
            res = backup_database(conn=conn, target_dir=target_dir)

            msg = (
                "Backup database berhasil dibuat!\n\n"
                f"• Nama File : {res['file_name']}\n"
                f"• Lokasi    : {res['folder_path']}\n"
                f"• Ukuran    : {res['file_size_formatted']}\n\n"
                "Apakah Anda ingin membuka folder backup sekarang?"
            )
            open_folder = messagebox.askyesno(
                "Backup Berhasil",
                msg,
                icon="info",
                parent=self.parent,
            )
            if open_folder:
                try:
                    if sys.platform == "win32":
                        os.startfile(res["folder_path"])
                    else:
                        subprocess.Popen(["xdg-open", res["folder_path"]])
                except Exception as ex:
                    messagebox.showwarning(
                        "Peringatan",
                        f"Gagal membuka folder: {ex}",
                        parent=self.parent,
                    )
        except Exception as e:
            messagebox.showerror(
                "Gagal Backup Database",
                f"Terjadi kesalahan saat membackup database:\n{e}",
                parent=self.parent,
            )

    def _attach_tooltip(self, widget: tk.Widget, text: str) -> None:
        tip_win: Optional[tk.Toplevel] = None

        def _show(event=None) -> None:
            nonlocal tip_win
            if tip_win is not None:
                return
            x = widget.winfo_rootx() + 10
            y = widget.winfo_rooty() - 26
            tip_win = tk.Toplevel(widget)
            tip_win.wm_overrideredirect(True)
            tip_win.wm_geometry(f"+{x}+{y}")
            lbl = tk.Label(
                tip_win,
                text=text,
                background="#333333",
                foreground="#ffffff",
                padx=6,
                pady=2,
                font=("Segoe UI", 8),
            )
            lbl.pack()

        def _hide(event=None) -> None:
            nonlocal tip_win
            if tip_win is not None:
                tip_win.destroy()
                tip_win = None

        widget.bind("<Enter>", _show)
        widget.bind("<Leave>", _hide)

    def _update_sync_status_label(self) -> None:
        conn = self.item_service._get_conn()
        profile = get_active_profile(conn)
        if profile:
            last_sync = profile.get("last_sync_at")
            if last_sync:
                try:
                    from datetime import datetime
                    dt = datetime.fromisoformat(last_sync.replace("Z", "+00:00")).astimezone()
                    sync_str = dt.strftime("%d/%m %H:%M")
                except ValueError:
                    sync_str = last_sync[:16]
            else:
                sync_str = "Belum sync"

            pending_items = conn.execute(
                "SELECT COUNT(*) FROM items WHERE sync_status = 'pending'"
            ).fetchone()[0]
            pending_trans = conn.execute(
                "SELECT COUNT(*) FROM transactions WHERE sync_status = 'pending'"
            ).fetchone()[0]
            has_pending = (pending_items + pending_trans) > 0

            self.status_lbl.config(
                text=f"Terhubung: {profile['warehouse']} • Sync: {sync_str}"
            )
            self.btn_sync.config(text="🔄•" if has_pending else "🔄")
        else:
            self.status_lbl.config(text="Mode Offline")
            self.btn_sync.config(text="🔄")

    def _on_server_click(self) -> None:
        conn = self.item_service._get_conn()
        ServerDialog(self.parent, conn, on_profile_changed=self._update_sync_status_label)

    def _on_window_close(self) -> None:
        if self._sync_running:
            messagebox.showwarning(
                "Sinkronisasi Berjalan",
                "Sinkronisasi sedang berjalan. Mohon tunggu hingga selesai.",
                parent=self.parent,
            )
            return
        self.parent.destroy()

    def _set_sync_ui_locked(self, locked: bool) -> None:
        btn_names = (
            "btn_sync",
            "add_item_btn",
            "edit_item_btn",
            "del_item_btn",
            "btn_in",
            "btn_out",
            "btn_bulk_in",
            "btn_bulk_out",
            "btn_bulk_history",
            "edit_trans_btn",
            "del_trans_btn",
        )
        if locked:
            self._saved_btn_states = {}
            for name in btn_names:
                btn = getattr(self, name, None)
                if btn is not None:
                    try:
                        self._saved_btn_states[name] = str(btn.cget("state"))
                        btn.config(state="disabled")
                    except tk.TclError:
                        pass
        else:
            for name in btn_names:
                btn = getattr(self, name, None)
                if btn is not None:
                    prev_state = self._saved_btn_states.get(name, "normal")
                    try:
                        btn.config(state=prev_state)
                    except tk.TclError:
                        pass
            self._saved_btn_states = {}

    def _get_pending_total(self) -> int:
        conn = self.item_service._get_conn()
        pending_items = conn.execute(
            "SELECT COUNT(*) FROM items WHERE sync_status = 'pending'"
        ).fetchone()[0]
        pending_trans = conn.execute(
            "SELECT COUNT(*) FROM transactions WHERE sync_status = 'pending'"
        ).fetchone()[0]
        return int(pending_items) + int(pending_trans)

    def _trigger_auto_sync_if_enabled(self) -> None:
        conn = self.item_service._get_conn()
        profile = get_active_profile(conn)
        if not profile or not profile.get("access_token"):
            return
        if not bool(profile.get("auto_sync_on_save", 0)):
            return
        self._start_sync(mode="auto")

    def _on_sync_click(self) -> None:
        conn = self.item_service._get_conn()
        profile = get_active_profile(conn)
        if not profile or not profile.get("access_token"):
            messagebox.showinfo(
                "Belum Terhubung",
                "Silakan atur dan login ke profil server terlebih dahulu melalui tombol 'Koneksi Server'.",
                parent=self.parent,
            )
            return
        self._start_sync(mode="manual")

    def _start_sync(self, mode: str = "manual") -> None:
        if self._sync_running:
            self._sync_followup_needed = True
            return

        conn = self.item_service._get_conn()
        profile = get_active_profile(conn)
        if not profile or not profile.get("access_token"):
            return

        self._sync_running = True
        self._sync_followup_needed = False
        self._sync_mode = mode
        timeout = AUTO_SYNC_TIMEOUT_SECONDS if mode == "auto" else MANUAL_SYNC_TIMEOUT_SECONDS

        self._set_sync_ui_locked(True)
        self.sync_progress["value"] = 0
        if mode == "auto":
            self.status_lbl.config(text="Menyimpan & menyinkronkan...")

        def _worker() -> None:
            client = SyncClient(
                profile["address"],
                profile["address_key"],
                access_token=profile["access_token"],
                timeout=timeout,
            )
            svc = SyncService(conn, client, profile["id"], db_lock=self._sync_db_lock)
            try:
                res = svc.sync(
                    progress_callback=lambda pct, msg: self.parent.after(
                        0, lambda p=pct, m=msg: self._on_sync_progress(p, m)
                    )
                )
                self.parent.after(0, lambda r=res: self._on_sync_done(r))
            except SyncClientError as exc:
                self.parent.after(0, lambda err=str(exc), code=exc.code: self._on_sync_error(err, code))
            except Exception as exc:
                self.parent.after(0, lambda err=str(exc): self._on_sync_error(err, "error"))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_sync_progress(self, pct: int, msg: str) -> None:
        self.sync_progress["value"] = pct
        prefix = "Menyimpan & menyinkronkan... " if self._sync_mode == "auto" else ""
        self.status_lbl.config(text=f"{prefix}{msg}")

    def _on_sync_done(self, res: Any) -> None:
        finished_mode = self._sync_mode
        followup = self._sync_followup_needed
        self._sync_running = False
        self._sync_followup_needed = False
        self._set_sync_ui_locked(False)
        self.sync_progress["value"] = 100
        self._update_sync_status_label()
        self._load_items()

        if finished_mode == "manual":
            messagebox.showinfo(
                "Sinkronisasi Selesai",
                f"Push: {res.pushed_items} barang, {res.pushed_transactions} transaksi\n"
                f"Pull: {res.pulled_items} barang, {res.pulled_transactions} transaksi",
                parent=self.parent,
            )

        if followup:
            self._start_sync(mode="auto")

    def _on_sync_error(self, err: str, code: str = "error") -> None:
        finished_mode = self._sync_mode
        self._sync_running = False
        self._sync_followup_needed = False
        self._set_sync_ui_locked(False)

        if finished_mode == "auto":
            pending_total = self._get_pending_total()
            if code == "auth":
                self.status_lbl.config(
                    text=f"Sesi berakhir/ditolak. Login ulang di Koneksi Server • Pending: {pending_total}"
                )
            else:
                self.status_lbl.config(
                    text=f"Tersimpan lokal (offline/gagal sync) • Pending: {pending_total}"
                )
            self.btn_sync.config(text="🔄•" if pending_total > 0 else "🔄")
            return

        self._update_sync_status_label()
        messagebox.showerror("Sinkronisasi Gagal", err, parent=self.parent)
