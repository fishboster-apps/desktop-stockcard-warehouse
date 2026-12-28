"""Dialog for browsing and atomically deleting bulk transaction groups (v4.2.0)."""

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Callable, Dict, List, Optional

from src.services.trans_service import TransactionService
from src.ui.helpers import format_date_id, format_number_id


_DIR_MAP = {"Semua": None, "Masuk": "IN", "Keluar": "OUT"}


class BulkHistoryDialog(tk.Toplevel):
    """Browse grouped bulk transactions by bulk_group_uuid for the active item type."""

    def __init__(
        self,
        parent: tk.Misc,
        trans_service: TransactionService,
        item_type: str = "FINISHED_GOODS",
        on_changed: Optional[Callable[[], None]] = None,
    ) -> None:
        super().__init__(parent)
        self.trans_service = trans_service
        self.item_type = item_type if item_type in ("FINISHED_GOODS", "RAW_MATERIAL") else "FINISHED_GOODS"
        self.is_raw = self.item_type == "RAW_MATERIAL"
        self.on_changed = on_changed
        self.groups: List[Dict[str, Any]] = []
        self.selected_group_uuid: Optional[str] = None
        self.selected_group_count: int = 0

        type_label = "Bahan Baku" if self.is_raw else "Produk Jadi"
        self.title(f"Riwayat Input Massal — {type_label}")
        self.geometry("900x580")
        self.minsize(740, 460)
        self.transient(parent)
        self.grab_set()
        self.bind("<Escape>", lambda _e: self.destroy())

        self.var_direction = tk.StringVar(value="Semua")

        self._build_ui()
        self._load_groups()

    def _build_ui(self) -> None:
        container = ttk.Frame(self, padding=12)
        container.pack(fill="both", expand=True)

        # Footer (packed bottom-first for anti-cutoff)
        footer = ttk.Frame(container)
        footer.pack(side="bottom", fill="x", pady=(10, 0))
        ttk.Separator(footer, orient="horizontal").pack(fill="x", pady=(0, 8))

        btn_bar = ttk.Frame(footer)
        btn_bar.pack(fill="x")
        self.btn_delete_group = ttk.Button(
            btn_bar,
            text="Hapus Rombongan",
            style="Action.TButton",
            state="disabled",
            command=self._on_delete_group,
        )
        self.btn_delete_group.pack(side="left")
        ttk.Button(btn_bar, text="Tutup", style="Action.TButton", command=self.destroy).pack(side="right")

        # Filter bar
        filter_bar = ttk.Frame(container)
        filter_bar.pack(fill="x", pady=(0, 8))

        ttk.Label(filter_bar, text="Arah:").pack(side="left", padx=(0, 4))
        cb_dir = ttk.Combobox(
            filter_bar,
            textvariable=self.var_direction,
            state="readonly",
            width=10,
            values=("Semua", "Masuk", "Keluar"),
        )
        cb_dir.pack(side="left", padx=(0, 12))
        cb_dir.bind("<<ComboboxSelected>>", lambda _e: self._load_groups())

        btn_refresh = ttk.Button(
            filter_bar,
            text="🔄",
            width=3,
            style="Action.TButton",
            command=self._load_groups,
        )
        btn_refresh.pack(side="right")
        self._attach_tooltip(btn_refresh, "Muat Ulang")

        self.lbl_count = ttk.Label(filter_bar, text="")
        self.lbl_count.pack(side="right", padx=(0, 8))

        # Split pane: top = summary groups, bottom = group line items
        paned = ttk.PanedWindow(container, orient="vertical")
        paned.pack(fill="both", expand=True)

        top_frame = ttk.LabelFrame(paned, text="Daftar Rombongan Massal", padding=6)
        paned.add(top_frame, weight=3)

        if self.is_raw:
            cols = ("date", "dir", "desc", "count", "total", "user")
            self.group_tree = ttk.Treeview(top_frame, columns=cols, show="headings", selectmode="browse")
            self.group_tree.heading("date", text="Tanggal")
            self.group_tree.heading("dir", text="Arah")
            self.group_tree.heading("desc", text="Keterangan")
            self.group_tree.heading("count", text="Item")
            self.group_tree.heading("total", text="Total Nilai")
            self.group_tree.heading("user", text="Oleh")
            self.group_tree.column("date", width=95, anchor="center")
            self.group_tree.column("dir", width=75, anchor="center")
            self.group_tree.column("desc", width=330, anchor="w")
            self.group_tree.column("count", width=65, anchor="center")
            self.group_tree.column("total", width=130, anchor="e")
            self.group_tree.column("user", width=105, anchor="w")
        else:
            cols = ("date", "dir", "desc", "dist", "count", "user")
            self.group_tree = ttk.Treeview(top_frame, columns=cols, show="headings", selectmode="browse")
            self.group_tree.heading("date", text="Tanggal")
            self.group_tree.heading("dir", text="Arah")
            self.group_tree.heading("desc", text="Keterangan")
            self.group_tree.heading("dist", text="Distribusi")
            self.group_tree.heading("count", text="Item")
            self.group_tree.heading("user", text="Oleh")
            self.group_tree.column("date", width=95, anchor="center")
            self.group_tree.column("dir", width=75, anchor="center")
            self.group_tree.column("desc", width=290, anchor="w")
            self.group_tree.column("dist", width=170, anchor="w")
            self.group_tree.column("count", width=65, anchor="center")
            self.group_tree.column("user", width=105, anchor="w")

        vsb_g = ttk.Scrollbar(top_frame, orient="vertical", command=self.group_tree.yview)
        self.group_tree.configure(yscrollcommand=vsb_g.set)
        self.group_tree.pack(side="left", fill="both", expand=True)
        vsb_g.pack(side="right", fill="y")
        self.group_tree.bind("<<TreeviewSelect>>", self._on_group_selected)

        bot_frame = ttk.LabelFrame(paned, text="Detail Barang dalam Rombongan", padding=6)
        paned.add(bot_frame, weight=2)

        if self.is_raw:
            dcols = ("item", "batch", "exp", "in_qty", "out_qty", "total", "user")
            self.detail_tree = ttk.Treeview(bot_frame, columns=dcols, show="headings")
            self.detail_tree.heading("item", text="Barang")
            self.detail_tree.heading("batch", text="No. Batch")
            self.detail_tree.heading("exp", text="Exp")
            self.detail_tree.heading("in_qty", text="Masuk")
            self.detail_tree.heading("out_qty", text="Keluar")
            self.detail_tree.heading("total", text="Total")
            self.detail_tree.heading("user", text="Oleh")
            self.detail_tree.column("item", width=250, anchor="w")
            self.detail_tree.column("batch", width=105, anchor="w")
            self.detail_tree.column("exp", width=105, anchor="w")
            self.detail_tree.column("in_qty", width=80, anchor="e")
            self.detail_tree.column("out_qty", width=80, anchor="e")
            self.detail_tree.column("total", width=115, anchor="e")
            self.detail_tree.column("user", width=90, anchor="w")
        else:
            dcols = ("item", "batch", "dist", "in_qty", "out_qty", "user")
            self.detail_tree = ttk.Treeview(bot_frame, columns=dcols, show="headings")
            self.detail_tree.heading("item", text="Barang")
            self.detail_tree.heading("batch", text="No. Batch")
            self.detail_tree.heading("dist", text="Distribusi")
            self.detail_tree.heading("in_qty", text="Masuk")
            self.detail_tree.heading("out_qty", text="Keluar")
            self.detail_tree.heading("user", text="Oleh")
            self.detail_tree.column("item", width=280, anchor="w")
            self.detail_tree.column("batch", width=115, anchor="w")
            self.detail_tree.column("dist", width=165, anchor="w")
            self.detail_tree.column("in_qty", width=85, anchor="e")
            self.detail_tree.column("out_qty", width=85, anchor="e")
            self.detail_tree.column("user", width=95, anchor="w")

        vsb_d = ttk.Scrollbar(bot_frame, orient="vertical", command=self.detail_tree.yview)
        self.detail_tree.configure(yscrollcommand=vsb_d.set)
        self.detail_tree.pack(side="left", fill="both", expand=True)
        vsb_d.pack(side="right", fill="y")

    @staticmethod
    def _attach_tooltip(widget: tk.Widget, text: str) -> None:
        tip: Dict[str, Optional[tk.Toplevel]] = {"win": None}

        def _show(_event=None) -> None:
            if tip["win"] is not None:
                return
            x = widget.winfo_rootx() + 12
            y = widget.winfo_rooty() + widget.winfo_height() + 4
            win = tk.Toplevel(widget)
            win.wm_overrideredirect(True)
            win.wm_geometry(f"+{x}+{y}")
            lbl = tk.Label(win, text=text, background="#333333", foreground="#FFFFFF", padx=6, pady=2)
            lbl.pack()
            tip["win"] = win

        def _hide(_event=None) -> None:
            if tip["win"] is not None:
                tip["win"].destroy()
                tip["win"] = None

        widget.bind("<Enter>", _show)
        widget.bind("<Leave>", _hide)

    def _load_groups(self) -> None:
        direction = _DIR_MAP.get(self.var_direction.get())
        self.groups = self.trans_service.list_bulk_groups(
            item_type=self.item_type,
            direction=direction,
        )

        self.group_tree.delete(*self.group_tree.get_children())
        self.detail_tree.delete(*self.detail_tree.get_children())
        self.selected_group_uuid = None
        self.selected_group_count = 0
        self.btn_delete_group.config(state="disabled", text="Hapus Rombongan")

        for g in self.groups:
            dir_label = "Masuk" if g["direction"] == "IN" else "Keluar"
            if self.is_raw:
                total_str = f"Rp {format_number_id(g['total_value'])}" if g["total_value"] else "-"
                values = (
                    format_date_id(g["date"]),
                    dir_label,
                    g["description"] or "-",
                    int(g["item_count"]),
                    total_str,
                    g["created_by_username"] or "-",
                )
            else:
                values = (
                    format_date_id(g["date"]),
                    dir_label,
                    g["description"] or "-",
                    g["distribution"] or "-",
                    int(g["item_count"]),
                    g["created_by_username"] or "-",
                )
            self.group_tree.insert("", "end", iid=g["bulk_group_uuid"], values=values)

        self.lbl_count.config(text=f"Total: {len(self.groups)} rombongan")

    def _on_group_selected(self, _event=None) -> None:
        sel = self.group_tree.selection()
        if not sel:
            self.selected_group_uuid = None
            self.selected_group_count = 0
            self.detail_tree.delete(*self.detail_tree.get_children())
            self.btn_delete_group.config(state="disabled", text="Hapus Rombongan")
            return

        group_uuid = sel[0]
        rows = self.trans_service.get_bulk_group_items(group_uuid)
        self.selected_group_uuid = group_uuid
        self.selected_group_count = len(rows)

        self.detail_tree.delete(*self.detail_tree.get_children())
        for r in rows:
            unit = f" {r['item_unit']}" if r.get("item_unit") else ""
            item_label = f"{r['item_name']}{unit}"
            in_str = format_number_id(r["in_qty"]) if r["in_qty"] > 0 else "-"
            out_str = format_number_id(r["out_qty"]) if r["out_qty"] > 0 else "-"
            if self.is_raw:
                total_str = f"Rp {format_number_id(r['total_price'])}" if r["total_price"] else "-"
                values = (
                    item_label,
                    r["batch_no"] or "-",
                    r["exp"] or "-",
                    in_str,
                    out_str,
                    total_str,
                    r["created_by_username"] or "-",
                )
            else:
                values = (
                    item_label,
                    r["batch_no"] or "-",
                    r["distribution"] or "-",
                    in_str,
                    out_str,
                    r["created_by_username"] or "-",
                )
            self.detail_tree.insert("", "end", values=values)

        self.btn_delete_group.config(
            state="normal" if rows else "disabled",
            text=f"Hapus Rombongan ({len(rows)})" if rows else "Hapus Rombongan",
        )

    def _on_delete_group(self) -> None:
        if not self.selected_group_uuid or self.selected_group_count == 0:
            return
        if not messagebox.askyesno(
            "Konfirmasi Hapus Rombongan",
            f"Hapus {self.selected_group_count} transaksi dalam rombongan input massal ini?",
            icon="warning",
            parent=self,
        ):
            return

        self.trans_service.soft_delete_bulk_group(self.selected_group_uuid)
        self._load_groups()
        if self.on_changed:
            self.on_changed()
