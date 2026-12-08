"""Dialog form for creating, updating, and confirming deletion of master items."""

import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Any, Callable, Dict, Optional

from src.services.item_service import ItemService
from src.ui.helpers import (
    FONT_TITLE,
    FONT_SUBTITLE,
    FONT_BODY,
    FONT_BODY_BOLD,
    format_number_id,
    make_numeric_entry,
    parse_number_id,
    set_window_icon,
)


class ItemDialog(tk.Toplevel):
    """Modal dialog for adding or editing a master item."""

    def __init__(
        self,
        parent: tk.Widget,
        item_service: ItemService,
        item_type: str,
        item_data: Optional[Dict[str, Any]] = None,
        on_success: Optional[Callable[[Dict[str, Any]], None]] = None,
    ):
        super().__init__(parent)
        set_window_icon(self)
        self.item_service = item_service
        self.item_type = item_type.strip().upper()
        self.item_data = item_data
        self.on_success = on_success

        self.is_edit = item_data is not None
        type_display = "Produk Jadi" if self.item_type == "FINISHED_GOODS" else "Bahan Baku"

        action_title = "Ubah Item" if self.is_edit else "Tambah Item"
        self.title(f"{action_title} - {type_display}")
        self.transient(parent)
        self.resizable(False, False)
        self.grab_set()

        self._build_ui(action_title, type_display)
        self._center_window(parent)

        # Shortcuts: Enter to save, Esc to cancel
        self.bind("<Return>", lambda e: self._on_save())
        self.bind("<Escape>", lambda e: self.destroy())

    def _center_window(self, parent: tk.Widget, width: int = 480, height: int = 390) -> None:
        self.minsize(width, 0)
        self.update_idletasks()
        req_h = max(height, self.winfo_reqheight())
        try:
            p_x = parent.winfo_rootx()
            p_y = parent.winfo_rooty()
            p_w = parent.winfo_width()
            x = p_x + max(0, (p_w - width) // 2)
            y = max(20, p_y + 100)
        except Exception:
            x = 200
            y = 120
        self.geometry(f"{width}x{req_h}+{x}+{y}")

    def _build_ui(self, action_title: str, type_display: str) -> None:
        container = ttk.Frame(self, padding=20)
        container.pack(fill="both", expand=True)

        # Header Title (16 pt)
        header_lbl = ttk.Label(
            container,
            text=f"{action_title} ({type_display})",
            font=FONT_TITLE,
        )
        header_lbl.pack(anchor="w", pady=(0, 16))

        # Form fields container
        form_frame = ttk.Frame(container)
        form_frame.pack(fill="x", expand=True)

        # 1. Kode Item (Optional)
        ttk.Label(form_frame, text="Kode Item:", font=FONT_BODY_BOLD).grid(
            row=0, column=0, sticky="w", pady=6
        )
        self.code_var = tk.StringVar(value=(self.item_data.get("code") or "") if self.is_edit else "")
        self.code_entry = ttk.Entry(form_frame, textvariable=self.code_var, font=FONT_BODY)
        self.code_entry.grid(row=0, column=1, sticky="ew", pady=6, padx=(10, 0))

        # 2. Nama Item (Required)
        ttk.Label(form_frame, text="Nama Item *:", font=FONT_BODY_BOLD).grid(
            row=1, column=0, sticky="w", pady=6
        )
        self.name_var = tk.StringVar(value=(self.item_data.get("name") or "") if self.is_edit else "")
        self.name_entry = ttk.Entry(form_frame, textvariable=self.name_var, font=FONT_BODY)
        self.name_entry.grid(row=1, column=1, sticky="ew", pady=6, padx=(10, 0))

        # 3. Satuan (Optional, free text)
        ttk.Label(form_frame, text="Satuan:", font=FONT_BODY_BOLD).grid(
            row=2, column=0, sticky="w", pady=6
        )
        self.unit_var = tk.StringVar(value=(self.item_data.get("unit") or "") if self.is_edit else "")
        self.unit_entry = ttk.Entry(form_frame, textvariable=self.unit_var, font=FONT_BODY)
        self.unit_entry.grid(row=2, column=1, sticky="ew", pady=6, padx=(10, 0))

        # 4. Catatan (Optional, free text)
        ttk.Label(form_frame, text="Catatan:", font=FONT_BODY_BOLD).grid(
            row=3, column=0, sticky="w", pady=6
        )
        self.notes_var = tk.StringVar(value=(self.item_data.get("notes") or "") if self.is_edit else "")
        self.notes_entry = ttk.Entry(form_frame, textvariable=self.notes_var, font=FONT_BODY)
        self.notes_entry.grid(row=3, column=1, sticky="ew", pady=6, padx=(10, 0))

        form_frame.columnconfigure(1, weight=1)

        # Collapsible Opsi Lanjutan (Kategori untuk semua; Harga Acuan khusus Bahan Baku)
        default_lp = float((self.item_data or {}).get("latest_price") or 0.0)
        default_cat = (self.item_data or {}).get("category") or ""
        self._adv_expanded = tk.BooleanVar(value=False)
        self.category_var = tk.StringVar(value=default_cat)
        self.latest_price_var = tk.StringVar(value=format_number_id(default_lp) if default_lp else "0")

        self._adv_toggle = ttk.Label(
            container,
            text="▶ Opsi Lanjutan",
            font=FONT_BODY_BOLD,
            cursor="hand2",
        )
        self._adv_toggle.pack(anchor="w", pady=(8, 0))

        self._adv_frame = ttk.Frame(container)
        ttk.Label(self._adv_frame, text="Kategori:", font=FONT_BODY_BOLD).grid(
            row=0, column=0, sticky="w", pady=6
        )
        self.category_entry = ttk.Entry(
            self._adv_frame, textvariable=self.category_var, font=FONT_BODY
        )
        self.category_entry.grid(row=0, column=1, sticky="ew", pady=6, padx=(10, 0))

        if self.item_type == "RAW_MATERIAL":
            ttk.Label(self._adv_frame, text="Harga Acuan (Rp):", font=FONT_BODY_BOLD).grid(
                row=1, column=0, sticky="w", pady=6
            )
            self.latest_price_entry = ttk.Entry(
                self._adv_frame, textvariable=self.latest_price_var, font=FONT_BODY, justify="right"
            )
            self.latest_price_entry.grid(row=1, column=1, sticky="ew", pady=6, padx=(10, 0))
            make_numeric_entry(self.latest_price_entry)

        self._adv_frame.columnconfigure(1, weight=1)

        def _toggle_adv(_e=None) -> None:
            exp = not self._adv_expanded.get()
            self._adv_expanded.set(exp)
            if exp:
                self._adv_toggle.config(text="▼ Opsi Lanjutan")
                self._adv_frame.pack(fill="x", after=self._adv_toggle)
            else:
                self._adv_toggle.config(text="▶ Opsi Lanjutan")
                self._adv_frame.pack_forget()
            self.update_idletasks()
            self.geometry(f"480x{self.winfo_reqheight()}")

        self._adv_toggle.bind("<Button-1>", _toggle_adv)

        # Inline Error Message
        self.error_var = tk.StringVar()
        self.error_lbl = ttk.Label(
            container,
            textvariable=self.error_var,
            font=FONT_BODY,
            foreground="#D32F2F",
        )
        self.error_lbl.pack(anchor="w", pady=(8, 0))

        # Buttons (10 pt standard actions)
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
            text="Simpan (Enter)",
            style="Action.TButton",
            command=self._on_save,
        )
        save_btn.pack(side="right")

        # Initial focus on Name entry for quick input
        self.name_entry.focus_set()

    def _on_save(self) -> None:
        self.error_var.set("")
        name = self.name_var.get().strip()
        code = self.code_var.get().strip() or None
        unit = self.unit_var.get().strip() or None
        notes = self.notes_var.get().strip() or None

        if not name:
            self.error_var.set("Nama item wajib diisi.")
            self.name_entry.focus_set()
            return

        category = self.category_var.get().strip() or None
        raw_lp = self.latest_price_var.get().strip()
        try:
            latest_price = parse_number_id(raw_lp) if raw_lp else 0.0
            if latest_price < 0:
                self.error_var.set("Harga acuan tidak boleh negatif.")
                return
        except ValueError as ve:
            self.error_var.set(str(ve))
            return

        try:
            if self.is_edit:
                assert self.item_data is not None
                updated_item = self.item_service.update_item(
                    item_id=self.item_data["id"],
                    code=code,
                    name=name,
                    unit=unit,
                    notes=notes,
                    latest_price=latest_price,
                    category=category,
                )
                result_item = updated_item
            else:
                new_item = self.item_service.create_item(
                    item_type=self.item_type,
                    code=code,
                    name=name,
                    unit=unit,
                    notes=notes,
                    latest_price=latest_price,
                    category=category,
                )
                result_item = new_item

            if self.on_success:
                self.on_success(result_item)
            self.destroy()

        except sqlite3.IntegrityError:
            self.error_var.set(f"Kode item '{code}' sudah digunakan pada kategori ini.")
            self.code_entry.focus_set()
        except ValueError as ve:
            self.error_var.set(str(ve))
        except Exception as e:
            self.error_var.set(f"Terjadi kesalahan: {e}")


def confirm_delete_item(
    parent: tk.Widget,
    item_service: ItemService,
    item_id: int,
    on_deleted: Optional[Callable[[], None]] = None,
) -> bool:
    """Prompt safety confirmation dialog before cascade deleting an item."""
    try:
        info = item_service.get_delete_info(item_id)
    except Exception as e:
        messagebox.showerror("Kesalahan", f"Gagal membaca data item: {e}", parent=parent)
        return False

    item = info["item"]
    count = info["transaction_count"]

    if count > 0:
        message = (
            f"Item '{item['name']}' memiliki {count} riwayat transaksi.\n\n"
            "PERINGATAN: Menghapus item ini akan menghapus SELURUH riwayat "
            "transaksinya secara permanen dan tidak dapat dikembalikan.\n\n"
            "Apakah Anda yakin ingin tetap menghapus item ini beserta seluruh transaksinya?"
        )
    else:
        message = f"Apakah Anda yakin ingin menghapus item '{item['name']}'?"

    confirmed = messagebox.askyesno(
        title="Konfirmasi Hapus Item",
        message=message,
        icon="warning",
        parent=parent,
    )

    if confirmed:
        try:
            success = item_service.delete_item(item_id)
            if success:
                if on_deleted:
                    on_deleted()
                return True
            else:
                messagebox.showerror("Gagal", "Gagal menghapus item dari database.", parent=parent)
        except Exception as e:
            messagebox.showerror("Kesalahan", f"Terjadi kesalahan saat menghapus: {e}", parent=parent)

    return False
