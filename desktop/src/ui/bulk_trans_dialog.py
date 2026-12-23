"""Dialog form for recording bulk transactions (Masuk/Keluar) across multiple items."""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Any, Callable, Dict, List, Optional, Tuple

from src.services.trans_service import TransactionService
from src.ui.helpers import (
    FONT_TITLE,
    FONT_BODY,
    FONT_BODY_BOLD,
    DateEntryWidget,
    format_number_id,
    make_numeric_entry,
    parse_number_id,
    set_window_icon,
)


class AutocompleteEntry(ttk.Entry):
    """Entry widget with live floating popup suggestion listbox matching name & code."""

    def __init__(
        self,
        master=None,
        items: Optional[List[Dict[str, Any]]] = None,
        all_values: Optional[List[str]] = None,
        on_select: Optional[Callable[[Dict[str, Any]], None]] = None,
        **kwargs,
    ):
        super().__init__(master, **kwargs)
        self.on_select = on_select
        self.popup: Optional[tk.Toplevel] = None
        self.listbox: Optional[tk.Listbox] = None
        self.next_widget: Optional[tk.Widget] = None
        self.on_nav_enter: Optional[Callable[[], Any]] = None
        self.on_nav_up: Optional[Callable[[], Any]] = None
        self.on_nav_down: Optional[Callable[[], Any]] = None
        self.current_matches: List[Tuple[str, str, str, Dict[str, Any]]] = []
        self.filtered_values: Optional[List[str]] = None

        # Cached tuples: (disp_text, pure_name, search_key_lower, item_dict)
        self.cached: List[Tuple[str, str, str, Dict[str, Any]]] = []
        self._cached_lower: List[Tuple[str, str]] = []
        self.all_values: List[str] = []

        if items:
            self.set_items(items)
        elif all_values:
            self.set_all_values(all_values)

        self.bind("<KeyRelease>", self._on_keyrelease, add="+")
        self.bind("<Down>", self._on_down)
        self.bind("<Up>", self._on_up)
        self.bind("<Return>", self._on_return)
        self.bind("<Escape>", lambda e: self._hide_popup())
        self.bind("<FocusOut>", self._on_focus_out, add="+")

    def set_items(self, items: List[Dict[str, Any]]) -> None:
        """Cache item records with both name and code for fast dual-field matching."""
        self.cached = []
        self.all_values = []
        self.filtered_values = None
        for it in items:
            name = it.get("name") or ""
            code = it.get("code") or ""
            if not name and not code:
                continue
            disp = f"{name}  [{code}]" if code else name
            search_key = f"{name} {code}".lower()
            self.cached.append((disp, name, search_key, it))
            if name:
                self.all_values.append(name)
        self._cached_lower = [(c[1], c[2]) for c in self.cached]

    def set_all_values(self, values: List[str]) -> None:
        """Backward-compatible setter for plain string list."""
        self.all_values = list(values)
        self.filtered_values = None
        self.cached = [(v, v, v.lower(), {"name": v, "code": ""}) for v in self.all_values]
        self._cached_lower = [(c[1], c[2]) for c in self.cached]

    def set(self, val: str) -> None:
        """Set entry text value."""
        self.delete(0, "end")
        self.insert(0, val)

    def __getitem__(self, key):
        if key == "values":
            if self.filtered_values is not None:
                return tuple(self.filtered_values)
            return tuple(c[1] for c in self.cached)
        return super().__getitem__(key)

    def __setitem__(self, key, value):
        if key == "values":
            self.set_all_values(list(value))
        else:
            super().__setitem__(key, value)

    def _ensure_popup(self) -> None:
        if self.popup is None or not self.popup.winfo_exists():
            self.popup = tk.Toplevel(self)
            self.popup.wm_overrideredirect(True)
            self.popup.configure(bg="#cccccc")
            frame = tk.Frame(self.popup, bg="#ffffff", bd=1, relief="solid")
            frame.pack(fill="both", expand=True)

            self.listbox = tk.Listbox(
                frame,
                bd=0,
                highlightthickness=0,
                font=FONT_BODY,
                selectbackground="#0078d4",
                selectforeground="#ffffff",
                activestyle="none",
            )
            self.listbox.pack(fill="both", expand=True)
            self.listbox.bind("<ButtonRelease-1>", self._on_listbox_click)

    def _show_popup(self, matches: List[Tuple[str, str, str, Dict[str, Any]]]) -> None:
        self._ensure_popup()
        self.current_matches = matches
        self.listbox.delete(0, "end")
        for disp, name, key, it in matches:
            self.listbox.insert("end", f" {disp}")
        self.listbox.selection_set(0)
        self.listbox.activate(0)

        x = self.winfo_rootx()
        y = self.winfo_rooty() + max(self.winfo_height(), 31)
        w = max(self.winfo_width(), 260)
        h = min(len(matches), 6) * 24 + 4
        self.popup.wm_geometry(f"{w}x{h}+{x}+{y}")
        self.popup.deiconify()
        self.popup.lift()

    def _hide_popup(self) -> None:
        if self.popup and self.popup.winfo_exists():
            self.popup.withdraw()

    def _on_keyrelease(self, event) -> None:
        if event.keysym in ("Up", "Down", "Return", "Escape", "Tab"):
            return
        query = self.get().strip().lower()
        if not query:
            self.filtered_values = None
            self._hide_popup()
            return
        matches = [c for c in self.cached if query in c[2]]
        self.filtered_values = [c[1] for c in matches]
        if matches:
            self._show_popup(matches)
        else:
            self._hide_popup()

    def _on_down(self, event=None) -> Optional[str]:
        if self.popup and self.popup.winfo_exists() and self.popup.winfo_viewable():
            cur = self.listbox.curselection()
            idx = (cur[0] + 1) if cur else 0
            if idx < self.listbox.size():
                self.listbox.selection_clear(0, "end")
                self.listbox.selection_set(idx)
                self.listbox.activate(idx)
                self.listbox.see(idx)
            return "break"
        if self.on_nav_down:
            res = self.on_nav_down()
            if res is not None:
                return res
        if self.cached:
            query = self.get().strip().lower()
            matches = [c for c in self.cached if query in c[2]] if query else self.cached[:10]
            if matches:
                self._show_popup(matches)
                return "break"
        return None

    def _on_up(self, event=None) -> Optional[str]:
        if self.popup and self.popup.winfo_exists() and self.popup.winfo_viewable():
            cur = self.listbox.curselection()
            idx = (cur[0] - 1) if cur else 0
            if idx >= 0:
                self.listbox.selection_clear(0, "end")
                self.listbox.selection_set(idx)
                self.listbox.activate(idx)
                self.listbox.see(idx)
            return "break"
        if self.on_nav_up:
            res = self.on_nav_up()
            if res is not None:
                return res
        return None

    def _choose_item(self, idx: int) -> None:
        if 0 <= idx < len(self.current_matches):
            chosen = self.current_matches[idx]
            self.delete(0, "end")
            self.insert(0, chosen[1])  # Insert pure name
            self.icursor("end")
            self._hide_popup()
            if self.on_select:
                self.on_select(chosen[3])
            try:
                self.event_generate("<<ItemChosen>>")
                self.event_generate("<<ComboboxSelected>>")
            except Exception:
                pass
            if self.on_nav_enter:
                self.on_nav_enter()
            elif self.next_widget and self.next_widget.winfo_exists():
                self.next_widget.focus_set()

    def _on_return(self, event=None) -> Optional[str]:
        if self.popup and self.popup.winfo_exists() and self.popup.winfo_viewable():
            cur = self.listbox.curselection()
            if cur:
                self._choose_item(cur[0])
                return "break"
        if self.on_nav_enter:
            res = self.on_nav_enter()
            if res is not None:
                return res
        if self.next_widget and self.next_widget.winfo_exists():
            self.next_widget.focus_set()
            return "break"
        return None

    def _on_listbox_click(self, event) -> None:
        cur = self.listbox.curselection()
        if cur:
            self._choose_item(cur[0])

    def _on_focus_out(self, event) -> None:
        self.after(150, self._check_focus_out)

    def _check_focus_out(self) -> None:
        try:
            focused = self.winfo_toplevel().focus_get()
            if focused not in (self, self.listbox):
                self._hide_popup()
        except Exception:
            self._hide_popup()

    def destroy(self) -> None:
        if self.popup and self.popup.winfo_exists():
            try:
                self.popup.destroy()
            except Exception:
                pass
        self.popup = None
        self.listbox = None
        super().destroy()


# Backward-compatible alias
SearchableCombobox = AutocompleteEntry


class BulkTransactionDialog(tk.Toplevel):
    """Modal dialog for recording multi-item incoming or outgoing transactions in a single batch."""

    def __init__(
        self,
        parent: tk.Widget,
        trans_service: TransactionService,
        category: str,  # 'FINISHED_GOODS' or 'RAW_MATERIAL'
        items: List[Dict[str, Any]],
        initial_type: str = "IN",  # 'IN' or 'OUT'
        on_success: Optional[Callable[[List[int]], None]] = None,
    ):
        super().__init__(parent)
        set_window_icon(self)
        self.trans_service = trans_service
        self.category = category
        self.items = items
        self.trans_type = initial_type.strip().upper()
        self.on_success = on_success

        # Map display strings to item dicts
        self.display_to_item: Dict[str, Dict[str, Any]] = {}
        self.item_display_options: List[str] = []
        for it in self.items:
            code = it.get("code") or ""
            name = it.get("name") or ""
            # The display option for UI dropdown is pure item name (no code prefix)
            if name:
                self.item_display_options.append(name)
                self.display_to_item[name] = it
                self.display_to_item[name.lower()] = it
            # Also map [code] name and code for backward compatibility
            if code and name:
                legacy_disp = f"[{code}] {name}"
                self.display_to_item[legacy_disp] = it
                self.display_to_item[legacy_disp.lower()] = it
            if code:
                self.display_to_item[code] = it
                self.display_to_item[code.lower()] = it

        # List of row data dicts:
        # {
        #   "frame": ttk.Frame,
        #   "no_lbl": ttk.Label,
        #   "item_combo": ttk.Combobox,
        #   "batch_entry": ttk.Entry,
        #   "dist_exp_entry": ttk.Entry,
        #   "qty_entry": ttk.Entry,
        #   "del_btn": ttk.Button,
        # }
        self.row_widgets: List[Dict[str, Any]] = []
        self.last_focused_widget: Optional[tk.Widget] = None

        is_finished = self.category == "FINISHED_GOODS"
        cat_name = "Produk Jadi" if is_finished else "Bahan Baku"
        type_str = "Barang Masuk (+)" if self.trans_type == "IN" else "Barang Keluar (-)"
        self.title(f"Input Massal: {type_str} - {cat_name}")
        self.transient(parent)
        self.minsize(860, 560)
        self.grab_set()

        self._build_ui()
        self._center_window(parent)

        # Start with 3 default rows
        for _ in range(3):
            self._add_row()
        self._update_summary()

        # Keyboard shortcuts
        self.bind("<Escape>", lambda e: self.destroy())
        self.bind("<Control-s>", self._on_ctrl_s)
        self.bind("<Control-S>", self._on_ctrl_s)
        self.bind("<MouseWheel>", self._on_mousewheel)

    def _center_window(self, parent: tk.Widget, width: int = 920, height: int = 640) -> None:
        try:
            p_x = parent.winfo_rootx()
            p_y = parent.winfo_rooty()
            p_w = parent.winfo_width()
            p_h = parent.winfo_height()
            x = p_x + max(0, (p_w - width) // 2)
            y = p_y + max(0, (p_h - height) // 2)
        except Exception:
            x = 120
            y = 100
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _build_ui(self) -> None:
        main_frame = ttk.Frame(self, padding=(18, 14, 18, 14))
        main_frame.pack(fill="both", expand=True)

        # ----------------------------------------------------------------------
        # 1. Header (Title & Subtitle)
        # ----------------------------------------------------------------------
        header_frame = ttk.Frame(main_frame)
        header_frame.pack(fill="x", pady=(0, 8))

        is_finished = self.category == "FINISHED_GOODS"
        cat_name = "Produk Jadi" if is_finished else "Bahan Baku"
        type_str = "Barang Masuk (+)" if self.trans_type == "IN" else "Barang Keluar (-)"
        title_color = "#2E7D32" if self.trans_type == "IN" else "#C62828"

        self.title_lbl = ttk.Label(
            header_frame,
            text=f"Input Massal: {type_str} ({cat_name})",
            font=FONT_TITLE,
            foreground=title_color,
        )
        self.title_lbl.pack(anchor="w")

        sub_text = (
            "Catat perpindahan multi-item sekaligus dalam satu dokumen/surat jalan."
        )
        ttk.Label(
            header_frame,
            text=sub_text,
            font=FONT_BODY,
            foreground="#666666",
        ).pack(anchor="w", pady=(2, 0))

        # ----------------------------------------------------------------------
        # 2. Shared Inputs (Tanggal, Keterangan, Distribusi) - Single Row Layout
        # ----------------------------------------------------------------------
        shared_card = ttk.LabelFrame(main_frame, text=" Informasi Bersama (Header) ", padding=(14, 8, 14, 10))
        shared_card.pack(fill="x", pady=(0, 8))

        r_header = ttk.Frame(shared_card)
        r_header.pack(fill="x")

        self.type_var = tk.StringVar(value=self.trans_type)

        ttk.Label(r_header, text="Tanggal *:", font=FONT_BODY_BOLD).pack(side="left", padx=(0, 6))
        self.date_widget = DateEntryWidget(r_header)
        self.date_widget.pack(side="left", padx=(0, 16))

        ttk.Label(r_header, text="Keterangan *:", font=FONT_BODY_BOLD).pack(side="left", padx=(0, 6))
        self.desc_var = tk.StringVar()
        self.desc_entry = ttk.Entry(r_header, textvariable=self.desc_var, font=FONT_BODY)
        self.desc_entry.pack(side="left", fill="x", expand=True, padx=(0, 16 if is_finished else 0))

        if is_finished:
            ttk.Label(r_header, text="Distribusi:", font=FONT_BODY_BOLD).pack(side="left", padx=(0, 6))
            self.dist_var = tk.StringVar()
            self.dist_entry = ttk.Entry(r_header, textvariable=self.dist_var, font=FONT_BODY, width=22)
            self.dist_entry.pack(side="left")
            self.desc_entry.bind("<Return>", lambda e: self.dist_entry.focus_set())
            self.dist_entry.bind("<Return>", lambda e: self._focus_first_row_item())
        else:
            self.dist_var = tk.StringVar(value="")
            self.dist_entry = None
            self.desc_entry.bind("<Return>", lambda e: self._focus_first_row_item())

        # ----------------------------------------------------------------------
        # 3. Footer (Summary Counters & Save / Cancel Buttons) - Anchored to Bottom
        # ----------------------------------------------------------------------
        footer_container = ttk.Frame(main_frame)
        footer_container.pack(side="bottom", fill="x", pady=(8, 0))

        ttk.Separator(footer_container, orient="horizontal").pack(fill="x", pady=(0, 8))

        footer_frame = ttk.Frame(footer_container)
        footer_frame.pack(fill="x")

        self.summary_lbl = ttk.Label(
            footer_frame,
            text="Ringkasan: 0 baris valid  |  Total Kuantitas: 0",
            font=FONT_BODY_BOLD,
            foreground="#333333",
        )
        self.summary_lbl.pack(side="left", anchor="w")

        btn_box = ttk.Frame(footer_frame)
        btn_box.pack(side="right")

        cancel_btn = ttk.Button(
            btn_box,
            text="Batal",
            style="Action.TButton",
            command=self.destroy,
        )
        cancel_btn.pack(side="left", padx=(0, 8))

        save_btn_text = "💾 Simpan Masuk (Ctrl+S)" if self.trans_type == "IN" else "💾 Simpan Keluar (Ctrl+S)"
        self.save_btn = ttk.Button(
            btn_box,
            text=save_btn_text,
            style="Action.TButton",
            command=self._on_save,
        )
        self.save_btn.pack(side="left")

        # ----------------------------------------------------------------------
        # 4. Dynamic Items Table (Scrollable Canvas) - Expands to Fill Space
        # ----------------------------------------------------------------------
        table_container = ttk.Frame(main_frame)
        table_container.pack(side="top", fill="both", expand=True, pady=(0, 8))

        # Table Column Headers (22px right padding to compensate for scrollbar)
        self.col_header = ttk.Frame(table_container, padding=(4, 4, 22, 4))
        self.col_header.pack(fill="x")
        col_header = self.col_header

        if is_finished:
            col_header.columnconfigure(0, weight=0, minsize=40)
            col_header.columnconfigure(1, weight=1)
            col_header.columnconfigure(2, weight=0, minsize=120)
            col_header.columnconfigure(3, weight=0, minsize=90)
            col_header.columnconfigure(4, weight=0, minsize=0)
            col_header.columnconfigure(5, weight=0, minsize=150)
            col_header.columnconfigure(6, weight=0, minsize=35)

            ttk.Label(col_header, text="No", font=FONT_BODY_BOLD, anchor="center").grid(
                row=0, column=0, padx=(0, 6), sticky="ew"
            )
            ttk.Label(col_header, text="Nama Barang *", font=FONT_BODY_BOLD, anchor="w").grid(
                row=0, column=1, padx=(0, 8), sticky="ew"
            )
            ttk.Label(col_header, text="No. Batch", font=FONT_BODY_BOLD, anchor="w").grid(
                row=0, column=2, padx=(0, 8), sticky="ew"
            )
            ttk.Label(col_header, text="Jumlah *", font=FONT_BODY_BOLD, anchor="e").grid(
                row=0, column=3, padx=(0, 8), sticky="ew"
            )
            ttk.Label(col_header, text="Catatan", font=FONT_BODY_BOLD, anchor="w").grid(
                row=0, column=5, padx=(0, 8), sticky="ew"
            )
            ttk.Label(col_header, text="Aksi", font=FONT_BODY_BOLD, anchor="center").grid(
                row=0, column=6, sticky="ew"
            )
            self._price_col_idx = 4
        else:
            col_header.columnconfigure(0, weight=0, minsize=40)
            col_header.columnconfigure(1, weight=1)
            col_header.columnconfigure(2, weight=0, minsize=110)
            col_header.columnconfigure(3, weight=0, minsize=120)
            col_header.columnconfigure(4, weight=0, minsize=90)
            col_header.columnconfigure(5, weight=0, minsize=0)
            col_header.columnconfigure(6, weight=0, minsize=120)
            col_header.columnconfigure(7, weight=0, minsize=35)

            ttk.Label(col_header, text="No", font=FONT_BODY_BOLD, anchor="center").grid(
                row=0, column=0, padx=(0, 6), sticky="ew"
            )
            ttk.Label(col_header, text="Nama Barang *", font=FONT_BODY_BOLD, anchor="w").grid(
                row=0, column=1, padx=(0, 8), sticky="ew"
            )
            ttk.Label(col_header, text="No. Batch", font=FONT_BODY_BOLD, anchor="w").grid(
                row=0, column=2, padx=(0, 8), sticky="ew"
            )
            ttk.Label(col_header, text="Exp", font=FONT_BODY_BOLD, anchor="w").grid(
                row=0, column=3, padx=(0, 8), sticky="ew"
            )
            ttk.Label(col_header, text="Jumlah *", font=FONT_BODY_BOLD, anchor="e").grid(
                row=0, column=4, padx=(0, 8), sticky="ew"
            )
            ttk.Label(col_header, text="Catatan", font=FONT_BODY_BOLD, anchor="w").grid(
                row=0, column=6, padx=(0, 8), sticky="ew"
            )
            ttk.Label(col_header, text="Aksi", font=FONT_BODY_BOLD, anchor="center").grid(
                row=0, column=7, sticky="ew"
            )
            self._price_col_idx = 5

        self.price_header_lbl = ttk.Label(
            col_header, text="Harga (Rp)", font=FONT_BODY_BOLD, anchor="e"
        )
        self.price_header_lbl.grid(row=0, column=self._price_col_idx, padx=(0, 8), sticky="ew")
        self.price_header_lbl.grid_remove()

        # Scrollable Canvas
        canvas_frame = ttk.Frame(table_container)
        canvas_frame.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(canvas_frame, borderwidth=0, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(canvas_frame, orient="vertical", command=self.canvas.yview)
        self.rows_frame = ttk.Frame(self.canvas)

        self.rows_frame_id = self.canvas.create_window((0, 0), window=self.rows_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        self.rows_frame.bind("<Configure>", self._on_frame_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)

        # Mousewheel scrolling
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.rows_frame.bind("<MouseWheel>", self._on_mousewheel)
        canvas_frame.bind("<MouseWheel>", self._on_mousewheel)

        # Tampilkan Harga checkbox right above Add Row Button (khusus Bahan Baku)
        adv_bar = ttk.Frame(table_container)
        self.show_price_var = tk.BooleanVar(value=False)
        if not is_finished:
            adv_bar.pack(fill="x", pady=(6, 0))
            ttk.Checkbutton(
                adv_bar,
                text="Tampilkan Harga",
                variable=self.show_price_var,
                command=self._toggle_price_column,
            ).pack(side="left")

        # Add Row Button directly below table
        btn_bar = ttk.Frame(table_container)
        btn_bar.pack(fill="x", pady=(4, 0))

        add_row_btn = ttk.Button(
            btn_bar,
            text="+ Tambah Baris",
            style="Action.TButton",
            command=self._add_row,
        )
        add_row_btn.pack(side="left")

        tip_lbl = ttk.Label(
            btn_bar,
            text="💡 Tip: Enter untuk lanjut kolom/baris baru. ↑/↓ navigasi baris. Ctrl+Del hapus baris. Ctrl+S simpan.",
            font=FONT_BODY,
            foreground="#777777",
        )
        tip_lbl.pack(side="left", padx=(12, 0))

    def _on_frame_configure(self, event=None) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event) -> None:
        canvas_width = event.width
        self.canvas.itemconfig(self.rows_frame_id, width=canvas_width)

    def _on_type_changed(self) -> None:
        self.trans_type = self.type_var.get()
        is_finished = self.category == "FINISHED_GOODS"
        cat_name = "Produk Jadi" if is_finished else "Bahan Baku"
        type_str = "Barang Masuk (+)" if self.trans_type == "IN" else "Barang Keluar (-)"
        title_color = "#2E7D32" if self.trans_type == "IN" else "#C62828"
        save_btn_text = "💾 Simpan Masuk (Ctrl+S)" if self.trans_type == "IN" else "💾 Simpan Keluar (Ctrl+S)"

        self.title(f"Input Massal: {type_str} - {cat_name}")
        if hasattr(self, "title_lbl"):
            self.title_lbl.configure(text=f"Input Massal: {type_str} ({cat_name})", foreground=title_color)
        if hasattr(self, "save_btn"):
            self.save_btn.configure(text=save_btn_text)
        self._update_summary()

    def _on_mousewheel(self, event) -> str:
        """Handle mouse wheel scrolling on Windows (delta / 120)."""
        if hasattr(self, "canvas") and self.canvas and self.canvas.winfo_exists():
            delta = int(-1 * (event.delta / 120)) if event.delta else 0
            if delta != 0:
                self.canvas.yview_scroll(delta, "units")
        return "break"

    def _get_field_names(self) -> List[str]:
        """Return ordered list of interactive field names in a row."""
        if self.category == "FINISHED_GOODS":
            return ["item_combo", "batch_entry", "qty_entry", "notes_entry"]
        return ["item_combo", "batch_entry", "exp_entry", "qty_entry", "notes_entry"]

    def _focus_widget(self, widget: Optional[tk.Widget]) -> None:
        """Set focus and select all text within entry widget."""
        if widget and widget.winfo_exists():
            self.last_focused_widget = widget
            widget.focus_set()
            if isinstance(widget, ttk.Entry):
                try:
                    widget.select_range(0, "end")
                    widget.icursor("end")
                except Exception:
                    pass

    def _on_entry_focus_in(self, event) -> None:
        """Auto-select full text when an entry receives focus."""
        widget = event.widget
        if isinstance(widget, ttk.Entry):
            self.after(10, lambda: widget.select_range(0, "end") if widget.winfo_exists() else None)

    def _focus_first_row_item(self) -> None:
        """Focus the item_combo in the first row."""
        if self.row_widgets and "item_combo" in self.row_widgets[0]:
            self._focus_widget(self.row_widgets[0]["item_combo"])

    def _on_field_enter(self, row_idx: int, field_name: str) -> str:
        """Horizontal forward navigation on Enter:
        Item -> Batch -> [Exp] -> Qty -> Notes -> Next Row (Item).
        """
        fields = self._get_field_names()
        if field_name not in fields or not (0 <= row_idx < len(self.row_widgets)):
            return "break"

        curr_idx = fields.index(field_name)
        if curr_idx < len(fields) - 1:
            next_name = fields[curr_idx + 1]
            next_widget = self.row_widgets[row_idx].get(next_name)
            self._focus_widget(next_widget)
        else:
            # At last field in current row (notes_entry): advance to next row or add new row
            if row_idx == len(self.row_widgets) - 1:
                self._add_row()
                if self.row_widgets:
                    self._focus_widget(self.row_widgets[-1]["item_combo"])
            elif row_idx + 1 < len(self.row_widgets):
                self._focus_widget(self.row_widgets[row_idx + 1]["item_combo"])
        return "break"

    def _on_field_prev(self, row_idx: int, field_name: str) -> str:
        """Horizontal backward navigation on Shift+Enter:
        Notes -> Qty -> [Exp] -> Batch -> Item -> Prev Row (Notes).
        """
        fields = self._get_field_names()
        if field_name not in fields or not (0 <= row_idx < len(self.row_widgets)):
            return "break"

        curr_idx = fields.index(field_name)
        if curr_idx > 0:
            prev_name = fields[curr_idx - 1]
            prev_widget = self.row_widgets[row_idx].get(prev_name)
            self._focus_widget(prev_widget)
        else:
            if row_idx > 0:
                prev_row = self.row_widgets[row_idx - 1]
                self._focus_widget(prev_row.get("notes_entry") or prev_row.get("qty_entry"))
        return "break"

    def _on_field_up(self, row_idx: int, field_name: str) -> str:
        """Vertical upward navigation on Up arrow to the same field in the previous row."""
        if row_idx > 0 and row_idx - 1 < len(self.row_widgets):
            prev_widget = self.row_widgets[row_idx - 1].get(field_name)
            self._focus_widget(prev_widget)
        return "break"

    def _on_field_down(self, row_idx: int, field_name: str) -> str:
        """Vertical downward navigation on Down arrow to the same field in the next row."""
        if row_idx + 1 < len(self.row_widgets):
            next_widget = self.row_widgets[row_idx + 1].get(field_name)
            self._focus_widget(next_widget)
        return "break"

    def _on_delete_row_shortcut(self, row_idx: int, field_name: str) -> str:
        """Delete row shortcut (Ctrl+Delete / Shift+Delete) and keep focus on a valid row."""
        if len(self.row_widgets) <= 1:
            if self.row_widgets:
                r = self.row_widgets[0]
                r["item_combo"].set("")
                r["batch_entry"].delete(0, "end")
                if r.get("exp_entry"):
                    r["exp_entry"].delete(0, "end")
                r["qty_entry"].delete(0, "end")
                r["notes_entry"].delete(0, "end")
                self._focus_widget(r["item_combo"])
                self._update_summary()
            return "break"

        if 0 <= row_idx < len(self.row_widgets):
            frame = self.row_widgets[row_idx]["frame"]
            self._remove_row(frame)
            new_idx = min(row_idx, len(self.row_widgets) - 1)
            target_row = self.row_widgets[new_idx]
            target_widget = target_row.get(field_name) or target_row["item_combo"]
            self._focus_widget(target_widget)
        return "break"

    def _bind_row_navigation(self, row_dict: Dict[str, Any], r_idx: int) -> None:
        """Bind keyboard navigation and shortcuts for all widgets in a row."""
        item_combo: AutocompleteEntry = row_dict["item_combo"]
        batch_entry: ttk.Entry = row_dict["batch_entry"]
        exp_entry: Optional[ttk.Entry] = row_dict.get("exp_entry")
        qty_entry: ttk.Entry = row_dict["qty_entry"]
        notes_entry: ttk.Entry = row_dict["notes_entry"]

        # Item combo (AutocompleteEntry)
        item_combo.next_widget = batch_entry
        item_combo.on_nav_enter = lambda: self._on_field_enter(r_idx, "item_combo")
        item_combo.on_nav_up = lambda: self._on_field_up(r_idx, "item_combo")
        item_combo.on_nav_down = lambda: self._on_field_down(r_idx, "item_combo")
        item_combo.bind("<Shift-Return>", lambda e, r=r_idx: self._on_field_prev(r, "item_combo"))
        item_combo.bind("<Control-Delete>", lambda e, r=r_idx: self._on_delete_row_shortcut(r, "item_combo"))
        item_combo.bind("<Shift-Delete>", lambda e, r=r_idx: self._on_delete_row_shortcut(r, "item_combo"))

        # Batch Entry
        batch_entry.bind("<Return>", lambda e, r=r_idx: self._on_field_enter(r, "batch_entry"))
        batch_entry.bind("<Shift-Return>", lambda e, r=r_idx: self._on_field_prev(r, "batch_entry"))
        batch_entry.bind("<Up>", lambda e, r=r_idx: self._on_field_up(r, "batch_entry"))
        batch_entry.bind("<Down>", lambda e, r=r_idx: self._on_field_down(r, "batch_entry"))
        batch_entry.bind("<Control-Delete>", lambda e, r=r_idx: self._on_delete_row_shortcut(r, "batch_entry"))
        batch_entry.bind("<Shift-Delete>", lambda e, r=r_idx: self._on_delete_row_shortcut(r, "batch_entry"))
        batch_entry.bind("<FocusIn>", self._on_entry_focus_in, add="+")

        # Exp Entry (if present)
        if exp_entry:
            exp_entry.bind("<Return>", lambda e, r=r_idx: self._on_field_enter(r, "exp_entry"))
            exp_entry.bind("<Shift-Return>", lambda e, r=r_idx: self._on_field_prev(r, "exp_entry"))
            exp_entry.bind("<Up>", lambda e, r=r_idx: self._on_field_up(r, "exp_entry"))
            exp_entry.bind("<Down>", lambda e, r=r_idx: self._on_field_down(r, "exp_entry"))
            exp_entry.bind("<Control-Delete>", lambda e, r=r_idx: self._on_delete_row_shortcut(r, "exp_entry"))
            exp_entry.bind("<Shift-Delete>", lambda e, r=r_idx: self._on_delete_row_shortcut(r, "exp_entry"))
            exp_entry.bind("<FocusIn>", self._on_entry_focus_in, add="+")

        # Qty Entry
        qty_entry.bind("<Return>", lambda e, r=r_idx: self._on_field_enter(r, "qty_entry"))
        qty_entry.bind("<Shift-Return>", lambda e, r=r_idx: self._on_field_prev(r, "qty_entry"))
        qty_entry.bind("<Up>", lambda e, r=r_idx: self._on_field_up(r, "qty_entry"))
        qty_entry.bind("<Down>", lambda e, r=r_idx: self._on_field_down(r, "qty_entry"))
        qty_entry.bind("<Control-Delete>", lambda e, r=r_idx: self._on_delete_row_shortcut(r, "qty_entry"))
        qty_entry.bind("<Shift-Delete>", lambda e, r=r_idx: self._on_delete_row_shortcut(r, "qty_entry"))
        qty_entry.bind("<FocusIn>", self._on_entry_focus_in, add="+")

        # Notes Entry
        notes_entry.bind("<Return>", lambda e, r=r_idx: self._on_field_enter(r, "notes_entry"))
        notes_entry.bind("<Shift-Return>", lambda e, r=r_idx: self._on_field_prev(r, "notes_entry"))
        notes_entry.bind("<Up>", lambda e, r=r_idx: self._on_field_up(r, "notes_entry"))
        notes_entry.bind("<Down>", lambda e, r=r_idx: self._on_field_down(r, "notes_entry"))
        notes_entry.bind("<Control-Delete>", lambda e, r=r_idx: self._on_delete_row_shortcut(r, "notes_entry"))
        notes_entry.bind("<Shift-Delete>", lambda e, r=r_idx: self._on_delete_row_shortcut(r, "notes_entry"))
        notes_entry.bind("<FocusIn>", self._on_entry_focus_in, add="+")

    def _add_row(self) -> None:
        idx = len(self.row_widgets) + 1
        is_finished = self.category == "FINISHED_GOODS"
        row_frame = ttk.Frame(self.rows_frame, padding=(4, 2, 4, 2))
        row_frame.pack(fill="x", expand=True)

        if is_finished:
            row_frame.columnconfigure(0, weight=0, minsize=40)
            row_frame.columnconfigure(1, weight=1)
            row_frame.columnconfigure(2, weight=0, minsize=120)
            row_frame.columnconfigure(3, weight=0, minsize=90)
            row_frame.columnconfigure(4, weight=0, minsize=95 if self.show_price_var.get() else 0)
            row_frame.columnconfigure(5, weight=0, minsize=150)
            row_frame.columnconfigure(6, weight=0, minsize=35)

            no_lbl = ttk.Label(row_frame, text=str(idx), anchor="center", font=FONT_BODY)
            no_lbl.grid(row=0, column=0, padx=(0, 6), sticky="ew")

            item_combo = AutocompleteEntry(
                row_frame,
                items=self.items,
                all_values=self.item_display_options,
                font=FONT_BODY,
                width=15,
            )
            item_combo.grid(row=0, column=1, padx=(0, 8), sticky="ew")
            item_combo.bind("<<ComboboxSelected>>", lambda e: self._update_summary())
            item_combo.bind("<<ItemChosen>>", lambda e: self._update_summary())
            item_combo.bind("<FocusOut>", lambda e: self._update_summary(), add="+")

            batch_entry = ttk.Entry(row_frame, width=12, font=FONT_BODY)
            batch_entry.grid(row=0, column=2, padx=(0, 8), sticky="ew")

            qty_entry = ttk.Entry(row_frame, width=9, font=FONT_BODY, justify="right")
            qty_entry.grid(row=0, column=3, padx=(0, 8), sticky="ew")
            make_numeric_entry(qty_entry)
            qty_entry.bind("<KeyRelease>", lambda e: self._update_summary())

            notes_entry = ttk.Entry(row_frame, width=15, font=FONT_BODY)
            notes_entry.grid(row=0, column=5, padx=(0, 8), sticky="ew")

            del_btn = ttk.Button(
                row_frame,
                text="✕",
                width=3,
                style="RowAction.TButton",
                takefocus=False,
                command=lambda f=row_frame: self._remove_row(f),
            )
            del_btn.grid(row=0, column=6, sticky="ew")

            exp_entry = None
        else:
            row_frame.columnconfigure(0, weight=0, minsize=40)
            row_frame.columnconfigure(1, weight=1)
            row_frame.columnconfigure(2, weight=0, minsize=110)
            row_frame.columnconfigure(3, weight=0, minsize=120)
            row_frame.columnconfigure(4, weight=0, minsize=90)
            row_frame.columnconfigure(5, weight=0, minsize=95 if self.show_price_var.get() else 0)
            row_frame.columnconfigure(6, weight=0, minsize=120)
            row_frame.columnconfigure(7, weight=0, minsize=35)

            no_lbl = ttk.Label(row_frame, text=str(idx), anchor="center", font=FONT_BODY)
            no_lbl.grid(row=0, column=0, padx=(0, 6), sticky="ew")

            item_combo = AutocompleteEntry(
                row_frame,
                items=self.items,
                all_values=self.item_display_options,
                font=FONT_BODY,
                width=15,
            )
            item_combo.grid(row=0, column=1, padx=(0, 8), sticky="ew")
            item_combo.bind("<<ComboboxSelected>>", lambda e: self._update_summary())
            item_combo.bind("<<ItemChosen>>", lambda e: self._update_summary())
            item_combo.bind("<FocusOut>", lambda e: self._update_summary(), add="+")

            batch_entry = ttk.Entry(row_frame, width=11, font=FONT_BODY)
            batch_entry.grid(row=0, column=2, padx=(0, 8), sticky="ew")

            exp_entry = ttk.Entry(row_frame, width=12, font=FONT_BODY)
            exp_entry.grid(row=0, column=3, padx=(0, 8), sticky="ew")

            qty_entry = ttk.Entry(row_frame, width=9, font=FONT_BODY, justify="right")
            qty_entry.grid(row=0, column=4, padx=(0, 8), sticky="ew")
            make_numeric_entry(qty_entry)
            qty_entry.bind("<KeyRelease>", lambda e: self._update_summary())

            notes_entry = ttk.Entry(row_frame, width=12, font=FONT_BODY)
            notes_entry.grid(row=0, column=6, padx=(0, 8), sticky="ew")

            del_btn = ttk.Button(
                row_frame,
                text="✕",
                width=3,
                style="RowAction.TButton",
                takefocus=False,
                command=lambda f=row_frame: self._remove_row(f),
            )
            del_btn.grid(row=0, column=7, sticky="ew")

        price_entry = ttk.Entry(row_frame, width=11, font=FONT_BODY, justify="right")
        price_entry.grid(row=0, column=self._price_col_idx, padx=(0, 8), sticky="ew")
        make_numeric_entry(price_entry)
        if not self.show_price_var.get():
            price_entry.grid_remove()

        row_dict = {
            "frame": row_frame,
            "no_lbl": no_lbl,
            "item_combo": item_combo,
            "batch_entry": batch_entry,
            "exp_entry": exp_entry,
            "dist_exp_entry": exp_entry,  # backward compatibility alias
            "notes_entry": notes_entry,
            "qty_entry": qty_entry,
            "price_entry": price_entry,
            "del_btn": del_btn,
        }
        item_combo.bind("<<ComboboxSelected>>", lambda e, rd=row_dict: self._on_row_item_changed(rd), add="+")
        item_combo.bind("<<ItemChosen>>", lambda e, rd=row_dict: self._on_row_item_changed(rd), add="+")
        item_combo.bind("<FocusOut>", lambda e, rd=row_dict: self._on_row_item_changed(rd), add="+")
        self.row_widgets.append(row_dict)
        self._bind_row_navigation(row_dict, idx - 1)
        row_frame.bind("<MouseWheel>", self._on_mousewheel)

        # Smooth auto-scroll without blocking synchronous idletasks
        self.canvas.yview_moveto(1.0)

    def _on_qty_enter(self, row_index: int) -> str:
        """Advance to next row or add row (kept for backward compatibility and test API)."""
        if row_index == len(self.row_widgets) - 1:
            self._add_row()
            if self.row_widgets:
                self._focus_widget(self.row_widgets[-1]["item_combo"])
        elif row_index + 1 < len(self.row_widgets):
            self._focus_widget(self.row_widgets[row_index + 1]["item_combo"])
        return "break"

    def _on_ctrl_s(self, event=None) -> str:
        """Keyboard shortcut handler for Ctrl+S."""
        self._on_save()
        return "break"

    def _remove_row(self, row_frame: ttk.Frame) -> None:
        """Remove a row widget, unbind listeners, and renumber the remaining rows."""
        target_dict = None
        for r in self.row_widgets:
            if r["frame"] == row_frame:
                target_dict = r
                break

        if target_dict:
            self.row_widgets.remove(target_dict)
            for w_name in ("item_combo", "batch_entry", "exp_entry", "qty_entry", "notes_entry", "del_btn"):
                w = target_dict.get(w_name)
                if w and w.winfo_exists():
                    for evt in (
                        "<Return>",
                        "<Shift-Return>",
                        "<Up>",
                        "<Down>",
                        "<Control-Delete>",
                        "<Shift-Delete>",
                        "<KeyRelease>",
                        "<FocusIn>",
                        "<FocusOut>",
                        "<<ComboboxSelected>>",
                        "<<ItemChosen>>",
                    ):
                        try:
                            w.unbind(evt)
                        except Exception:
                            pass

            if "item_combo" in target_dict and target_dict["item_combo"]:
                target_dict["item_combo"].on_nav_enter = None
                target_dict["item_combo"].on_nav_up = None
                target_dict["item_combo"].on_nav_down = None

            row_frame.destroy()
            target_dict.clear()

        self._renumber_rows()
        self._update_summary()

    def destroy(self) -> None:
        """Clean up all child frames, unbind listeners, and destroy dialog."""
        try:
            self.unbind("<MouseWheel>")
        except Exception:
            pass
        for r in list(self.row_widgets):
            try:
                r["frame"].destroy()
                r.clear()
            except Exception:
                pass
        self.row_widgets.clear()
        super().destroy()

    def _renumber_rows(self) -> None:
        """Update the serial numbers displayed on all rows and refresh navigation bindings."""
        for i, r in enumerate(self.row_widgets, start=1):
            r["no_lbl"].configure(text=str(i))
            self._bind_row_navigation(r, i - 1)

    def _find_item_by_display(self, raw_text: str) -> Optional[Dict[str, Any]]:
        """Find matching item dict from display text, name, or code."""
        chosen_disp = (raw_text or "").strip()
        if not chosen_disp:
            return None
        item = self.display_to_item.get(chosen_disp)
        if item:
            return item
        lower_disp = chosen_disp.lower()
        for disp_text, it in self.display_to_item.items():
            if (
                lower_disp == disp_text.lower()
                or lower_disp == it.get("name", "").lower()
                or lower_disp == (it.get("code") or "").lower()
            ):
                return it
        return None

    def _extract_rows(self) -> List[Dict[str, Any]]:
        """Extract and parse valid rows with a chosen item and qty > 0."""
        valid_rows: List[Dict[str, Any]] = []
        is_finished = self.category == "FINISHED_GOODS"

        for r in self.row_widgets:
            item = self._find_item_by_display(r["item_combo"].get())

            raw_qty = r["qty_entry"].get().strip()
            if not item and not raw_qty:
                # Completely empty row - skip
                continue

            try:
                qty_val = parse_number_id(raw_qty) if raw_qty else 0.0
            except ValueError:
                qty_val = 0.0

            if item and qty_val > 0:
                exp_val = r["exp_entry"].get().strip() or None if r.get("exp_entry") else None
                dist_val = self.dist_var.get().strip() or None if is_finished else None
                notes_val = r["notes_entry"].get().strip() or None if r.get("notes_entry") else None
                raw_price = r["price_entry"].get().strip() if r.get("price_entry") else ""
                try:
                    unit_price = parse_number_id(raw_price) if raw_price else float(item.get("latest_price") or 0.0)
                except ValueError:
                    unit_price = float(item.get("latest_price") or 0.0)
                valid_rows.append({
                    "item_id": item["id"],
                    "code": item.get("code", ""),
                    "name": item.get("name", ""),
                    "batch_no": r["batch_entry"].get().strip() or None,
                    "distribution": dist_val,
                    "exp": exp_val,
                    "notes": notes_val,
                    "qty": qty_val,
                    "unit_price": unit_price,
                })

        return valid_rows

    def _on_row_item_changed(self, row_dict: Dict[str, Any]) -> None:
        """Auto-fill row price from item's latest_price (> 0) when an item is selected."""
        item = self._find_item_by_display(row_dict["item_combo"].get())
        price_entry = row_dict.get("price_entry")
        if item and price_entry and not price_entry.get().strip():
            lp = float(item.get("latest_price") or 0.0)
            if lp > 0:
                price_entry.insert(0, format_number_id(lp))

    def _toggle_price_column(self) -> None:
        """Show or hide the optional unit price column across header and all rows."""
        show = self.show_price_var.get()
        if show:
            self.col_header.columnconfigure(self._price_col_idx, weight=0, minsize=95)
            self.price_header_lbl.grid()
            for r in self.row_widgets:
                r["frame"].columnconfigure(self._price_col_idx, weight=0, minsize=95)
                if r.get("price_entry"):
                    r["price_entry"].grid()
                    self._on_row_item_changed(r)
        else:
            self.col_header.columnconfigure(self._price_col_idx, weight=0, minsize=0)
            self.price_header_lbl.grid_remove()
            for r in self.row_widgets:
                r["frame"].columnconfigure(self._price_col_idx, weight=0, minsize=0)
                if r.get("price_entry"):
                    r["price_entry"].grid_remove()

    def _update_summary(self) -> None:
        """Recalculate summary stats for valid rows."""
        rows = self._extract_rows()
        total_items = len(rows)
        total_qty = sum(r["qty"] for r in rows)
        self.summary_lbl.configure(
            text=f"Ringkasan: {total_items} baris valid  |  Total Kuantitas: {format_number_id(total_qty)}"
        )

    def _on_save(self) -> None:
        """Validate input and save all bulk transactions atomically."""
        # 1. Validate date
        try:
            date_iso = self.date_widget.get_iso()
        except ValueError as ve:
            messagebox.showerror(
                "Format Tanggal Salah",
                str(ve),
                parent=self,
            )
            return

        # 2. Validate description
        desc = self.desc_var.get().strip()
        if not desc:
            messagebox.showwarning(
                "Keterangan Wajib Diisi",
                "Harap masukkan keterangan transaksi.",
                parent=self,
            )
            self.desc_entry.focus_set()
            return

        # 3. Extract and check valid rows
        valid_rows = self._extract_rows()
        if not valid_rows:
            messagebox.showwarning(
                "Baris Belum Diisi",
                "Harap isi minimal 1 baris item dengan nama barang dan jumlah > 0.",
                parent=self,
            )
            return

        trans_type = self.type_var.get().strip().upper()

        # 4. Check negative stock for outgoing transactions
        if trans_type == "OUT":
            try:
                negatives = self.trans_service.check_bulk_potential_negative(date_iso, valid_rows)
            except Exception as e:
                messagebox.showerror("Kesalahan Validasi", str(e), parent=self)
                return

            if negatives:
                items_msg = "\n".join(
                    f"• [{neg['code']}] {neg['name']}: Stok {format_number_id(neg['current_balance'])}, "
                    f"Keluar {format_number_id(neg['requested_qty'])} "
                    f"(Sisa: {format_number_id(neg['projected_balance'])})"
                    for neg in negatives
                )
                confirm_msg = (
                    f"Perhatian: Terdapat {len(negatives)} item yang melebihi sisa stok saat ini:\n\n"
                    f"{items_msg}\n\n"
                    f"Apakah Anda yakin ingin tetap melanjutkan penyimpanan?"
                )
                proceed = messagebox.askyesno(
                    "Peringatan Stok Minus",
                    confirm_msg,
                    icon="warning",
                    parent=self,
                )
                if not proceed:
                    return

        # 5. Save all rows atomically
        created_by_username = None
        try:
            from src.db.profile_repo import get_active_profile
            active_profile = get_active_profile(self.trans_service._get_conn())
            if active_profile and active_profile.get("access_token"):
                created_by_username = active_profile.get("username")
        except Exception:
            created_by_username = None

        try:
            created_ids = self.trans_service.record_bulk(
                trans_type=trans_type,
                date=date_iso,
                description=desc,
                items_data=valid_rows,
                created_by_username=created_by_username,
            )
        except Exception as e:
            messagebox.showerror(
                "Gagal Menyimpan",
                f"Terjadi kesalahan saat menyimpan transaksi massal:\n{e}",
                parent=self,
            )
            return

        messagebox.showinfo(
            "Sukses",
            f"Berhasil menyimpan {len(created_ids)} transaksi massal.",
            parent=self,
        )

        if self.on_success:
            self.on_success(created_ids)

        self.destroy()
