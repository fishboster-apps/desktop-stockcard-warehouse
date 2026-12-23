"""Dialog for browsing and atomically deleting bulk transaction groups (v4.2.0)."""

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Callable, Dict, List, Optional

from src.services.trans_service import TransactionService
from src.ui.helpers import format_date_id, format_number_id


class BulkHistoryDialog(tk.Toplevel):
    """Browse grouped bulk transactions by bulk_group_uuid with atomic group delete."""

    def __init__(
        self,
        parent: tk.Misc,
        trans_service: TransactionService,
        on_changed: Optional[Callable[[], None]] = None,
    ) -> None:
        super().__init__(parent)
        self.trans_service = trans_service
        self.on_changed = on_changed
        self.groups: List[Dict[str, Any]] = []
        self.selected_group_uuid: Optional[str] = None
        self.selected_group_count: int = 0

        self.title("Riwayat Input Massal")
        self.geometry("920x580")
        self.minsize(760, 460)
        self.transient(parent)
        self.grab_set()
        self.bind("<Escape>", lambda _e: self.destroy())

        self.var_direction = tk.StringVar(value="ALL")
        self.var_type = tk.StringVar(value="ALL")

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
            values=("ALL", "IN", "OUT"),
        )
        cb_dir.pack(side="left", padx=(0, 12))
        cb_dir.bind("<<ComboboxSelected>>", lambda _e: self._load_groups())

        ttk.Label(filter_bar, text="Tipe:").pack(side="left", padx=(0, 4))
        cb_type = ttk.Combobox(
            filter_bar,
            textvariable=self.var_type,
            state="readonly",
            width=16,
            values=("ALL", "FINISHED_GOODS", "RAW_MATERIAL"),
        )
        cb_type.pack(side="left", padx=(0, 12))
        cb_type.bind("<<ComboboxSelected>>", lambda _e: self._load_groups())

        ttk.Button(filter_bar, text="Muat Ulang", style="Action.TButton", command=self._load_groups).pack(side="left")
        self.lbl_count = ttk.Label(filter_bar, text="")
        self.lbl_count.pack(side="right")

        # Split pane: top = summary groups, bottom = group line items
        paned = ttk.PanedWindow(container, orient="vertical")
        paned.pack(fill="both", expand=True)

        top_frame = ttk.LabelFrame(paned, text="Daftar Rombongan Massal", padding=6)
        paned.add(top_frame, weight=3)

        cols = ("date", "dir", "type", "desc", "dist", "count", "total", "user")
        self.group_tree = ttk.Treeview(top_frame, columns=cols, show="headings", selectmode="browse")
        self.group_tree.heading("date", text="Tanggal")
        self.group_tree.heading("dir", text="Arah")
        self.group_tree.heading("type", text="Tipe")
        self.group_tree.heading("desc", text="Keterangan")
        self.group_tree.heading("dist", text="Distribusi")
        self.group_tree.heading("count", text="Item")
        self.group_tree.heading("total", text="Total Nilai")
        self.group_tree.heading("user", text="Oleh")

        self.group_tree.column("date", width=90, anchor="center")
        self.group_tree.column("dir", width=65, anchor="center")
        self.group_tree.column("type", width=95, anchor="center")
        self.group_tree.column("desc", width=220, anchor="w")
        self.group_tree.column("dist", width=120, anchor="w")
        self.group_tree.column("count", width=55, anchor="center")
        self.group_tree.column("total", width=105, anchor="e")
        self.group_tree.column("user", width=90, anchor="w")

        vsb_g = ttk.Scrollbar(top_frame, orient="vertical", command=self.group_tree.yview)
        self.group_tree.configure(yscrollcommand=vsb_g.set)
        self.group_tree.pack(side="left", fill="both", expand=True)
        vsb_g.pack(side="right", fill="y")
        self.group_tree.bind("<<TreeviewSelect>>", self._on_group_selected)

        bot_frame = ttk.LabelFrame(paned, text="Detail Barang dalam Rombongan", padding=6)
        paned.add(bot_frame, weight=2)

        dcols = ("item", "batch", "dist_exp", "in_qty", "out_qty", "total", "user")
        self.detail_tree = ttk.Treeview(bot_frame, columns=dcols, show="headings")
        self.detail_tree.heading("item", text="Barang")
        self.detail_tree.heading("batch", text="No. Batch")
        self.detail_tree.heading("dist_exp", text="Distribusi / Exp")
        self.detail_tree.heading("in_qty", text="Masuk")
        self.detail_tree.heading("out_qty", text="Keluar")
        self.detail_tree.heading("total", text="Total")
        self.detail_tree.heading("user", text="Oleh")

        self.detail_tree.column("item", width=250, anchor="w")
        self.detail_tree.column("batch", width=100, anchor="w")
        self.detail_tree.column("dist_exp", width=130, anchor="w")
        self.detail_tree.column("in_qty", width=80, anchor="e")
        self.detail_tree.column("out_qty", width=80, anchor="e")
        self.detail_tree.column("total", width=105, anchor="e")
        self.detail_tree.column("user", width=85, anchor="w")

        vsb_d = ttk.Scrollbar(bot_frame, orient="vertical", command=self.detail_tree.yview)
        self.detail_tree.configure(yscrollcommand=vsb_d.set)
        self.detail_tree.pack(side="left", fill="both", expand=True)
        vsb_d.pack(side="right", fill="y")

    def _load_groups(self) -> None:
        direction = self.var_direction.get()
        item_type = self.var_type.get()
        self.groups = self.trans_service.list_bulk_groups(
            item_type=None if item_type == "ALL" else item_type,
            direction=None if direction == "ALL" else direction,
        )

        self.group_tree.delete(*self.group_tree.get_children())
        self.detail_tree.delete(*self.detail_tree.get_children())
        self.selected_group_uuid = None
        self.selected_group_count = 0
        self.btn_delete_group.config(state="disabled", text="Hapus Rombongan")

        for g in self.groups:
            dir_label = "Masuk" if g["direction"] == "IN" else "Keluar"
            type_label = "Bahan Baku" if g["item_type"] == "RAW_MATERIAL" else "Produk Jadi"
            total_str = f"Rp {format_number_id(g['total_value'])}" if g["item_type"] == "RAW_MATERIAL" and g["total_value"] else "-"
            self.group_tree.insert(
                "",
                "end",
                iid=g["bulk_group_uuid"],
                values=(
                    format_date_id(g["date"]),
                    dir_label,
                    type_label,
                    g["description"] or "-",
                    g["distribution"] or "-",
                    int(g["item_count"]),
                    total_str,
                    g["created_by_username"] or "-",
                ),
            )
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
            dist_exp = r["exp"] if r["item_type"] == "RAW_MATERIAL" else r["distribution"]
            unit = f" {r['item_unit']}" if r.get("item_unit") else ""
            item_label = f"{r['item_name']}{unit}"
            in_str = format_number_id(r["in_qty"]) if r["in_qty"] > 0 else "-"
            out_str = format_number_id(r["out_qty"]) if r["out_qty"] > 0 else "-"
            total_str = f"Rp {format_number_id(r['total_price'])}" if r["item_type"] == "RAW_MATERIAL" and r["total_price"] else "-"
            self.detail_tree.insert(
                "",
                "end",
                values=(
                    item_label,
                    r["batch_no"] or "-",
                    dist_exp or "-",
                    in_str,
                    out_str,
                    total_str,
                    r["created_by_username"] or "-",
                ),
            )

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
