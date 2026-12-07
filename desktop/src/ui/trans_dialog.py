"""Dialog forms for recording incoming/outgoing transactions, editing, and confirmation."""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Any, Callable, Dict, List, Optional

from src.services.trans_service import TransactionService
from src.ui.helpers import (
    FONT_TITLE,
    FONT_SUBTITLE,
    FONT_BODY,
    FONT_BODY_BOLD,
    DateEntryWidget,
    format_date_id,
    format_number_id,
    make_numeric_entry,
    parse_number_id,
    set_window_icon,
)


def _attach_advanced_price_section(
    dialog: tk.Toplevel,
    container: ttk.Frame,
    default_price: float,
    qty_var: tk.StringVar,
    base_width: int = 500,
    base_height: int = 490,
) -> tuple[tk.StringVar, ttk.Entry, Callable[[], None]]:
    """Attach a collapsed-by-default 'Opsi Lanjutan' section with Harga Satuan & Total Harga."""
    is_expanded = tk.BooleanVar(value=False)
    initial_text = format_number_id(default_price) if default_price else "0"
    price_var = tk.StringVar(value=initial_text)
    total_var = tk.StringVar(value="0")

    toggle_btn = ttk.Label(
        container,
        text="▶ Opsi Lanjutan",
        font=FONT_BODY_BOLD,
        cursor="hand2",
    )
    toggle_btn.pack(anchor="w", pady=(8, 0))

    adv_frame = ttk.Frame(container)
    ttk.Label(adv_frame, text="Harga Satuan (Rp):", font=FONT_BODY_BOLD).grid(
        row=0, column=0, sticky="w", pady=6
    )
    price_entry = ttk.Entry(adv_frame, textvariable=price_var, font=FONT_BODY, justify="right")
    price_entry.grid(row=0, column=1, sticky="ew", pady=6, padx=(10, 0))
    make_numeric_entry(price_entry)

    ttk.Label(adv_frame, text="Total Harga (Rp):", font=FONT_BODY_BOLD).grid(
        row=1, column=0, sticky="w", pady=6
    )
    total_entry = ttk.Entry(
        adv_frame, textvariable=total_var, font=FONT_BODY, justify="right", state="readonly"
    )
    total_entry.grid(row=1, column=1, sticky="ew", pady=6, padx=(10, 0))
    adv_frame.columnconfigure(1, weight=1)

    def _recalc_total(*_args) -> None:
        try:
            q = parse_number_id(qty_var.get().strip()) if qty_var.get().strip() else 0.0
        except ValueError:
            q = 0.0
        try:
            p = parse_number_id(price_var.get().strip()) if price_var.get().strip() else 0.0
        except ValueError:
            p = 0.0
        tot = max(0.0, q * p)
        total_var.set(format_number_id(tot) if tot > 0 else "0")

    qty_var.trace_add("write", _recalc_total)
    price_var.trace_add("write", _recalc_total)
    _recalc_total()

    def _toggle(_event=None) -> None:
        expanded = not is_expanded.get()
        is_expanded.set(expanded)
        if expanded:
            toggle_btn.config(text="▼ Opsi Lanjutan")
            adv_frame.pack(fill="x", after=toggle_btn)
            dialog.geometry(f"{base_width}x{base_height + 90}")
        else:
            toggle_btn.config(text="▶ Opsi Lanjutan")
            adv_frame.pack_forget()
            dialog.geometry(f"{base_width}x{base_height}")

    toggle_btn.bind("<Button-1>", _toggle)
    return price_var, price_entry, _toggle


class TransactionDialog(tk.Toplevel):
    """Modal dialog for recording Masuk (Incoming) or Keluar (Outgoing) transactions."""

    def __init__(
        self,
        parent: tk.Widget,
        trans_service: TransactionService,
        item: Dict[str, Any],
        trans_type: str,  # "IN" or "OUT"
        on_success: Optional[Callable[[int], None]] = None,
    ):
        super().__init__(parent)
        set_window_icon(self)
        self.trans_service = trans_service
        self.item = item
        self.trans_type = trans_type.strip().upper()
        self.on_success = on_success

        is_in = self.trans_type == "IN"
        action_name = "Masuk" if is_in else "Keluar"

        self.title(f"Transaksi {action_name} - {item['name']}")
        self.transient(parent)
        self.resizable(False, False)
        self.grab_set()

        self._build_ui(action_name, is_in)
        self._center_window(parent)

        # Keyboard shortcuts: Enter to save, Esc to cancel
        self.bind("<Return>", lambda e: self._on_save())
        self.bind("<Escape>", lambda e: self.destroy())

    def _center_window(self, parent: tk.Widget, width: int = 500, height: int = 490) -> None:
        self.update_idletasks()
        try:
            p_x = parent.winfo_rootx()
            p_y = parent.winfo_rooty()
            p_w = parent.winfo_width()
            p_h = parent.winfo_height()
            x = p_x + max(0, (p_w - width) // 2)
            y = p_y + max(0, (p_h - height) // 2)
        except Exception:
            x = 200
            y = 200
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _build_ui(self, action_name: str, is_in: bool) -> None:
        container = ttk.Frame(self, padding=20)
        container.pack(fill="both", expand=True)

        # Header Title (16 pt)
        header_text = f"Catat Transaksi {action_name}"
        header_lbl = ttk.Label(container, text=header_text, font=FONT_TITLE)
        header_lbl.pack(anchor="w", pady=(0, 4))

        # Item info & current balance subtitle
        unit_str = self.item.get("unit") or ""
        curr_bal_str = format_number_id(self.item.get("current_balance", 0.0))
        code_str = f" [{self.item['code']}]" if self.item.get("code") else ""
        info_text = f"{self.item['name']}{code_str}  |  Sisa saat ini: {curr_bal_str} {unit_str}"
        info_lbl = ttk.Label(container, text=info_text, font=FONT_BODY, foreground="#555555")
        info_lbl.pack(anchor="w", pady=(0, 16))

        # Form fields container
        form_frame = ttk.Frame(container)
        form_frame.pack(fill="x", expand=True)

        # 1. Tanggal (default today)
        ttk.Label(form_frame, text="Tanggal *:", font=FONT_BODY_BOLD).grid(
            row=0, column=0, sticky="w", pady=6
        )
        self.date_widget = DateEntryWidget(form_frame)
        self.date_widget.grid(row=0, column=1, sticky="w", pady=6, padx=(10, 0))

        # 2. Keterangan (fokus awal)
        ttk.Label(form_frame, text="Keterangan *:", font=FONT_BODY_BOLD).grid(
            row=1, column=0, sticky="w", pady=6
        )
        self.desc_var = tk.StringVar()
        self.desc_entry = ttk.Entry(form_frame, textvariable=self.desc_var, font=FONT_BODY)
        self.desc_entry.grid(row=1, column=1, sticky="ew", pady=6, padx=(10, 0))

        is_raw = self.item.get("type") == "RAW_MATERIAL"

        # 3. Distribusi (khusus Produk Jadi) / Exp (khusus Bahan Baku)
        if is_raw:
            ttk.Label(form_frame, text="Exp (Kadaluarsa):", font=FONT_BODY_BOLD).grid(
                row=2, column=0, sticky="w", pady=6
            )
            self.exp_var = tk.StringVar()
            self.exp_entry = ttk.Entry(form_frame, textvariable=self.exp_var, font=FONT_BODY)
            self.exp_entry.grid(row=2, column=1, sticky="ew", pady=6, padx=(10, 0))
            self.dist_var = tk.StringVar(value="")
        else:
            ttk.Label(form_frame, text="Distribusi:", font=FONT_BODY_BOLD).grid(
                row=2, column=0, sticky="w", pady=6
            )
            self.dist_var = tk.StringVar()
            self.dist_entry = ttk.Entry(form_frame, textvariable=self.dist_var, font=FONT_BODY)
            self.dist_entry.grid(row=2, column=1, sticky="ew", pady=6, padx=(10, 0))
            self.exp_var = tk.StringVar(value="")

        # 4. No. Batch (opsional)
        ttk.Label(form_frame, text="No. Batch:", font=FONT_BODY_BOLD).grid(
            row=3, column=0, sticky="w", pady=6
        )
        self.batch_var = tk.StringVar()
        self.batch_entry = ttk.Entry(form_frame, textvariable=self.batch_var, font=FONT_BODY)
        self.batch_entry.grid(row=3, column=1, sticky="ew", pady=6, padx=(10, 0))

        # 5. Jumlah (positif)
        qty_label_text = f"Jumlah ({unit_str}) *:" if unit_str else "Jumlah *:"
        ttk.Label(form_frame, text=qty_label_text, font=FONT_BODY_BOLD).grid(
            row=4, column=0, sticky="w", pady=6
        )
        self.qty_var = tk.StringVar()
        self.qty_entry = ttk.Entry(form_frame, textvariable=self.qty_var, font=FONT_BODY)
        self.qty_entry.grid(row=4, column=1, sticky="ew", pady=6, padx=(10, 0))
        make_numeric_entry(self.qty_entry)

        # 6. Catatan (opsional)
        ttk.Label(form_frame, text="Catatan:", font=FONT_BODY_BOLD).grid(
            row=5, column=0, sticky="w", pady=6
        )
        self.notes_var = tk.StringVar()
        self.notes_entry = ttk.Entry(form_frame, textvariable=self.notes_var, font=FONT_BODY)
        self.notes_entry.grid(row=5, column=1, sticky="ew", pady=6, padx=(10, 0))

        form_frame.columnconfigure(1, weight=1)

        # Collapsible Opsi Lanjutan (khusus Bahan Baku)
        if is_raw:
            default_price = float(self.item.get("latest_price") or 0.0)
            self.price_var, self.price_entry, self._toggle_advanced = _attach_advanced_price_section(
                self, container, default_price=default_price, qty_var=self.qty_var
            )
        else:
            self.price_var = tk.StringVar(value="0")

        # Inline Error Message
        self.error_var = tk.StringVar()
        self.error_lbl = ttk.Label(
            container,
            textvariable=self.error_var,
            font=FONT_BODY,
            foreground="#D32F2F",
        )
        self.error_lbl.pack(anchor="w", pady=(8, 0))

        # Action Buttons
        btn_frame = ttk.Frame(container)
        btn_frame.pack(fill="x", pady=(16, 0), side="bottom")

        cancel_btn = ttk.Button(
            btn_frame,
            text="Batal (Esc)",
            style="Action.TButton",
            command=self.destroy,
        )
        cancel_btn.pack(side="right", padx=(8, 0))

        save_btn = ttk.Button(
            btn_frame,
            text=f"Simpan {action_name} (Enter)",
            style="Action.TButton",
            command=self._on_save,
        )
        save_btn.pack(side="right")

        # Initial focus on Description entry as specified in PRD
        self.desc_entry.focus_set()

    def _on_save(self) -> None:
        self.error_var.set("")

        # 1. Validate date
        try:
            date_iso = self.date_widget.get_iso()
        except ValueError as ve:
            self.error_var.set(str(ve))
            return

        # 2. Validate description
        description = self.desc_var.get().strip()
        if not description:
            self.error_var.set("Keterangan transaksi wajib diisi.")
            self.desc_entry.focus_set()
            return

        # 3. Validate quantity
        raw_qty = self.qty_var.get().strip()
        if not raw_qty:
            self.error_var.set("Jumlah transaksi wajib diisi.")
            self.qty_entry.focus_set()
            return
        try:
            qty = parse_number_id(raw_qty)
            if qty <= 0:
                self.error_var.set("Jumlah transaksi harus lebih besar dari 0.")
                self.qty_entry.focus_set()
                return
        except ValueError as ve:
            self.error_var.set(str(ve))
            self.qty_entry.focus_set()
            return

        is_raw = self.item.get("type") == "RAW_MATERIAL"
        distribution = None if is_raw else (self.dist_var.get().strip() or None)
        exp = (self.exp_var.get().strip() or None) if is_raw else None
        batch_no = self.batch_var.get().strip() or None
        notes = self.notes_var.get().strip() or None

        # 4. Check negative stock warning if Keluar (Outgoing)
        if self.trans_type == "OUT":
            check = self.trans_service.check_potential_negative(
                item_id=self.item["id"],
                date=date_iso,
                out_qty=qty,
            )
            if check["is_negative"]:
                unit_str = self.item.get("unit") or ""
                curr_str = format_number_id(check["current_balance_at_date"])
                qty_str = format_number_id(qty)
                proj_str = format_number_id(check["projected_balance"])
                date_display = self.date_widget.get()

                warning_msg = (
                    "PERINGATAN STOK MINUS!\n\n"
                    f"Pengeluaran ini melebihi sisa stok pada tanggal {date_display}.\n\n"
                    f"• Sisa stok saat ini : {curr_str} {unit_str}\n"
                    f"• Jumlah keluar      : {qty_str} {unit_str}\n"
                    f"• Proyeksi sisa      : {proj_str} {unit_str}\n\n"
                    "Apakah Anda ingin TETAP MENYIMPAN transaksi ini?"
                )
                proceed = messagebox.askyesno(
                    title="Peringatan Stok Minus",
                    message=warning_msg,
                    icon="warning",
                    parent=self,
                )
                if not proceed:
                    return

        # 5. Validate optional unit_price
        raw_price = self.price_var.get().strip()
        try:
            unit_price = parse_number_id(raw_price) if raw_price else 0.0
            if unit_price < 0:
                self.error_var.set("Harga satuan tidak boleh negatif.")
                return
        except ValueError as ve:
            self.error_var.set(str(ve))
            return

        # 6. Record transaction
        try:
            if self.trans_type == "IN":
                trans_id = self.trans_service.record_in(
                    item_id=self.item["id"],
                    date=date_iso,
                    description=description,
                    distribution=distribution,
                    exp=exp,
                    batch_no=batch_no,
                    qty=qty,
                    notes=notes,
                    unit_price=unit_price,
                )
            else:
                trans_id = self.trans_service.record_out(
                    item_id=self.item["id"],
                    date=date_iso,
                    description=description,
                    distribution=distribution,
                    exp=exp,
                    batch_no=batch_no,
                    qty=qty,
                    notes=notes,
                    unit_price=unit_price,
                )

            if self.on_success:
                self.on_success(trans_id)
            self.destroy()

        except Exception as e:
            self.error_var.set(f"Gagal menyimpan transaksi: {e}")


class EditTransactionDialog(tk.Toplevel):
    """Modal dialog for editing an existing transaction."""

    def __init__(
        self,
        parent: tk.Widget,
        trans_service: TransactionService,
        item: Dict[str, Any],
        trans_data: Dict[str, Any],
        on_success: Optional[Callable[[int], None]] = None,
    ):
        super().__init__(parent)
        set_window_icon(self)
        self.trans_service = trans_service
        self.item = item
        self.trans_data = trans_data
        self.on_success = on_success

        self.is_in = float(trans_data.get("in_qty", 0.0)) > 0
        action_name = "Masuk" if self.is_in else "Keluar"

        self.title(f"Ubah Transaksi {action_name} - {item['name']}")
        self.transient(parent)
        self.resizable(False, False)
        self.grab_set()

        self._build_ui(action_name)
        self._center_window(parent)

        self.bind("<Return>", lambda e: self._on_save())
        self.bind("<Escape>", lambda e: self.destroy())

    def _center_window(self, parent: tk.Widget, width: int = 500, height: int = 490) -> None:
        self.update_idletasks()
        try:
            p_x = parent.winfo_rootx()
            p_y = parent.winfo_rooty()
            p_w = parent.winfo_width()
            p_h = parent.winfo_height()
            x = p_x + max(0, (p_w - width) // 2)
            y = p_y + max(0, (p_h - height) // 2)
        except Exception:
            x = 200
            y = 200
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _build_ui(self, action_name: str) -> None:
        container = ttk.Frame(self, padding=20)
        container.pack(fill="both", expand=True)

        header_lbl = ttk.Label(container, text=f"Ubah Transaksi {action_name}", font=FONT_TITLE)
        header_lbl.pack(anchor="w", pady=(0, 4))

        unit_str = self.item.get("unit") or ""
        code_str = f" [{self.item['code']}]" if self.item.get("code") else ""
        info_text = f"Item: {self.item['name']}{code_str}"
        ttk.Label(container, text=info_text, font=FONT_BODY, foreground="#555555").pack(anchor="w", pady=(0, 16))

        form_frame = ttk.Frame(container)
        form_frame.pack(fill="x", expand=True)

        # 1. Tanggal
        ttk.Label(form_frame, text="Tanggal *:", font=FONT_BODY_BOLD).grid(row=0, column=0, sticky="w", pady=6)
        initial_date_id = format_date_id(self.trans_data.get("date", ""))
        self.date_widget = DateEntryWidget(form_frame, initial_date=initial_date_id)
        self.date_widget.grid(row=0, column=1, sticky="w", pady=6, padx=(10, 0))

        # 2. Keterangan
        ttk.Label(form_frame, text="Keterangan *:", font=FONT_BODY_BOLD).grid(row=1, column=0, sticky="w", pady=6)
        self.desc_var = tk.StringVar(value=self.trans_data.get("description", ""))
        self.desc_entry = ttk.Entry(form_frame, textvariable=self.desc_var, font=FONT_BODY)
        self.desc_entry.grid(row=1, column=1, sticky="ew", pady=6, padx=(10, 0))

        is_raw = self.item.get("type") == "RAW_MATERIAL"

        # 3. Distribusi (khusus Produk Jadi) / Exp (khusus Bahan Baku)
        if is_raw:
            ttk.Label(form_frame, text="Exp (Kadaluarsa):", font=FONT_BODY_BOLD).grid(row=2, column=0, sticky="w", pady=6)
            self.exp_var = tk.StringVar(value=self.trans_data.get("exp") or "")
            self.exp_entry = ttk.Entry(form_frame, textvariable=self.exp_var, font=FONT_BODY)
            self.exp_entry.grid(row=2, column=1, sticky="ew", pady=6, padx=(10, 0))
            self.dist_var = tk.StringVar(value="")
        else:
            ttk.Label(form_frame, text="Distribusi:", font=FONT_BODY_BOLD).grid(row=2, column=0, sticky="w", pady=6)
            self.dist_var = tk.StringVar(value=self.trans_data.get("distribution") or "")
            self.dist_entry = ttk.Entry(form_frame, textvariable=self.dist_var, font=FONT_BODY)
            self.dist_entry.grid(row=2, column=1, sticky="ew", pady=6, padx=(10, 0))
            self.exp_var = tk.StringVar(value="")

        # 4. No. Batch
        ttk.Label(form_frame, text="No. Batch:", font=FONT_BODY_BOLD).grid(row=3, column=0, sticky="w", pady=6)
        self.batch_var = tk.StringVar(value=self.trans_data.get("batch_no") or "")
        self.batch_entry = ttk.Entry(form_frame, textvariable=self.batch_var, font=FONT_BODY)
        self.batch_entry.grid(row=3, column=1, sticky="ew", pady=6, padx=(10, 0))

        # 5. Jumlah
        qty_val = self.trans_data.get("in_qty") if self.is_in else self.trans_data.get("out_qty")
        qty_str_init = format_number_id(qty_val)
        qty_label_text = f"Jumlah ({unit_str}) *:" if unit_str else "Jumlah *:"
        ttk.Label(form_frame, text=qty_label_text, font=FONT_BODY_BOLD).grid(row=4, column=0, sticky="w", pady=6)
        self.qty_var = tk.StringVar(value=qty_str_init)
        self.qty_entry = ttk.Entry(form_frame, textvariable=self.qty_var, font=FONT_BODY)
        self.qty_entry.grid(row=4, column=1, sticky="ew", pady=6, padx=(10, 0))
        make_numeric_entry(self.qty_entry)

        # 6. Catatan
        ttk.Label(form_frame, text="Catatan:", font=FONT_BODY_BOLD).grid(row=5, column=0, sticky="w", pady=6)
        self.notes_var = tk.StringVar(value=self.trans_data.get("notes") or "")
        self.notes_entry = ttk.Entry(form_frame, textvariable=self.notes_var, font=FONT_BODY)
        self.notes_entry.grid(row=5, column=1, sticky="ew", pady=6, padx=(10, 0))

        form_frame.columnconfigure(1, weight=1)

        # Collapsible Opsi Lanjutan (khusus Bahan Baku)
        if self.item.get("type") == "RAW_MATERIAL":
            default_price = float(self.trans_data.get("unit_price") or 0.0)
            self.price_var, self.price_entry, self._toggle_advanced = _attach_advanced_price_section(
                self, container, default_price=default_price, qty_var=self.qty_var
            )
        else:
            self.price_var = tk.StringVar(value="0")

        # Error label
        self.error_var = tk.StringVar()
        self.error_lbl = ttk.Label(container, textvariable=self.error_var, font=FONT_BODY, foreground="#D32F2F")
        self.error_lbl.pack(anchor="w", pady=(8, 0))

        # Buttons
        btn_frame = ttk.Frame(container)
        btn_frame.pack(fill="x", pady=(16, 0), side="bottom")

        ttk.Button(btn_frame, text="Batal (Esc)", style="Action.TButton", command=self.destroy).pack(side="right", padx=(8, 0))
        ttk.Button(btn_frame, text="Simpan Perubahan (Enter)", style="Action.TButton", command=self._on_save).pack(side="right")

        self.desc_entry.focus_set()

    def _on_save(self) -> None:
        self.error_var.set("")

        try:
            date_iso = self.date_widget.get_iso()
        except ValueError as ve:
            self.error_var.set(str(ve))
            return

        description = self.desc_var.get().strip()
        if not description:
            self.error_var.set("Keterangan transaksi wajib diisi.")
            self.desc_entry.focus_set()
            return

        raw_qty = self.qty_var.get().strip()
        if not raw_qty:
            self.error_var.set("Jumlah transaksi wajib diisi.")
            self.qty_entry.focus_set()
            return
        try:
            qty = parse_number_id(raw_qty)
            if qty <= 0:
                self.error_var.set("Jumlah transaksi harus lebih besar dari 0.")
                self.qty_entry.focus_set()
                return
        except ValueError as ve:
            self.error_var.set(str(ve))
            self.qty_entry.focus_set()
            return

        is_raw = self.item.get("type") == "RAW_MATERIAL"
        distribution = None if is_raw else (self.dist_var.get().strip() or None)
        exp = (self.exp_var.get().strip() or None) if is_raw else None
        batch_no = self.batch_var.get().strip() or None
        notes = self.notes_var.get().strip() or None

        # Check negative stock warning if Keluar
        if not self.is_in:
            check = self.trans_service.check_potential_negative(
                item_id=self.item["id"],
                date=date_iso,
                out_qty=qty,
                exclude_trans_id=self.trans_data["id"],
            )
            if check["is_negative"]:
                unit_str = self.item.get("unit") or ""
                curr_str = format_number_id(check["current_balance_at_date"])
                qty_str = format_number_id(qty)
                proj_str = format_number_id(check["projected_balance"])

                proceed = messagebox.askyesno(
                    title="Peringatan Stok Minus",
                    message=(
                        f"Pengeluaran ini melebihi sisa stok pada tanggal {self.date_widget.get()}.\n\n"
                        f"• Sisa saat ini: {curr_str} {unit_str}\n"
                        f"• Jumlah keluar: {qty_str} {unit_str}\n"
                        f"• Proyeksi sisa: {proj_str} {unit_str}\n\n"
                        "Tetap simpan perubahan transaksi?"
                    ),
                    icon="warning",
                    parent=self,
                )
                if not proceed:
                    return

        raw_price = self.price_var.get().strip()
        try:
            unit_price = parse_number_id(raw_price) if raw_price else 0.0
            if unit_price < 0:
                self.error_var.set("Harga satuan tidak boleh negatif.")
                return
        except ValueError as ve:
            self.error_var.set(str(ve))
            return

        try:
            in_q = qty if self.is_in else 0.0
            out_q = 0.0 if self.is_in else qty
            success = self.trans_service.update_transaction(
                trans_id=self.trans_data["id"],
                date=date_iso,
                description=description,
                distribution=distribution,
                exp=exp,
                batch_no=batch_no,
                notes=notes,
                in_qty=in_q,
                out_qty=out_q,
                unit_price=unit_price,
            )
            if success:
                if self.on_success:
                    self.on_success(self.trans_data["id"])
                self.destroy()
            else:
                self.error_var.set("Gagal memperbarui transaksi.")
        except Exception as e:
            self.error_var.set(f"Terjadi kesalahan: {e}")


def confirm_delete_transactions(
    parent: tk.Widget,
    trans_service: TransactionService,
    trans_ids: List[int],
    on_deleted: Optional[Callable[[], None]] = None,
) -> bool:
    """Prompt confirmation dialog before deleting multiple transactions."""
    count = len(trans_ids)
    if count == 0:
        return False
    if count == 1:
        msg = "Apakah Anda yakin ingin menghapus transaksi ini?"
    else:
        msg = (
            f"Apakah Anda yakin ingin menghapus {count} transaksi yang dipilih?\n\n"
            "Tindakan ini tidak dapat dibatalkan."
        )

    confirmed = messagebox.askyesno(
        title="Konfirmasi Hapus Transaksi",
        message=msg,
        icon="warning" if count > 1 else "question",
        parent=parent,
    )
    if confirmed:
        try:
            deleted_count = trans_service.delete_transactions(trans_ids)
            if deleted_count > 0:
                if on_deleted:
                    on_deleted()
                return True
            else:
                messagebox.showerror("Gagal", "Transaksi tidak ditemukan atau gagal dihapus.", parent=parent)
        except Exception as e:
            messagebox.showerror("Kesalahan", f"Gagal menghapus transaksi: {e}", parent=parent)

    return False


def confirm_delete_transaction(
    parent: tk.Widget,
    trans_service: TransactionService,
    trans_id: int,
    on_deleted: Optional[Callable[[], None]] = None,
) -> bool:
    """Prompt confirmation dialog before deleting a transaction."""
    return confirm_delete_transactions(
        parent=parent,
        trans_service=trans_service,
        trans_ids=[trans_id],
        on_deleted=on_deleted,
    )
