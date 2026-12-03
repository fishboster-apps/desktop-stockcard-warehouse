"""Dialog for managing Mumble-style server connection profiles."""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Callable, Dict, List, Optional

from src.db.profile_repo import (
    create_profile,
    delete_profile,
    list_profiles,
    set_active_profile,
    update_profile,
    update_profile_sync_state,
)
from src.services.sync_client import SyncClient, SyncClientError


class ServerDialog(tk.Toplevel):
    """Mumble-style server profile manager and auth dialog."""

    def __init__(
        self,
        parent: tk.Misc,
        conn: sqlite3.Connection,
        on_profile_changed: Optional[Callable[[], None]] = None,
    ) -> None:
        super().__init__(parent)
        self.conn = conn
        self.on_profile_changed = on_profile_changed
        self.profiles: List[Dict[str, Any]] = []
        self.selected_profile_id: Optional[int] = None

        self.title("Pengaturan Koneksi Server")
        self.geometry("680x430")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.var_profile_name = tk.StringVar()
        self.var_address = tk.StringVar()
        self.var_address_key = tk.StringVar()
        self.var_warehouse = tk.StringVar()
        self.var_warehouse_key = tk.StringVar()
        self.var_username = tk.StringVar()
        self.var_password = tk.StringVar()

        self._build_ui()
        self._load_profiles()

    def _build_ui(self) -> None:
        container = ttk.Frame(self, padding=12)
        container.pack(fill="both", expand=True)

        # Left: Saved profiles list
        left = ttk.Frame(container, width=210)
        left.pack(side="left", fill="y", padx=(0, 12))
        left.pack_propagate(False)

        ttk.Label(left, text="Profil Tersimpan", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 6))
        self.profile_list = tk.Listbox(left, exportselection=False)
        self.profile_list.pack(fill="both", expand=True)
        self.profile_list.bind("<<ListboxSelect>>", self._on_select_profile)

        list_btns = ttk.Frame(left)
        list_btns.pack(fill="x", pady=(6, 0))
        ttk.Button(list_btns, text="+ Baru", command=self._on_new_profile).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ttk.Button(list_btns, text="Hapus", command=self._on_delete_profile).pack(side="left", fill="x", expand=True)

        # Right: 6 Mumble-style fields + profile name
        right = ttk.Frame(container)
        right.pack(side="left", fill="both", expand=True)

        fields = [
            ("Nama Profil", self.var_profile_name, False),
            ("Address (URL / IP:Port)", self.var_address, False),
            ("Address Key", self.var_address_key, True),
            ("Warehouse (Kode Gudang)", self.var_warehouse, False),
            ("Warehouse Key", self.var_warehouse_key, True),
            ("Username", self.var_username, False),
            ("Password", self.var_password, True),
        ]

        for idx, (label, var, is_secret) in enumerate(fields):
            ttk.Label(right, text=label).grid(row=idx, column=0, sticky="w", pady=4, padx=(0, 8))
            entry = ttk.Entry(right, textvariable=var, show="*" if is_secret else "", width=34)
            entry.grid(row=idx, column=1, sticky="ew", pady=4)
            if is_secret:
                toggle_btn = ttk.Button(
                    right,
                    text="👁",
                    width=3,
                    command=lambda e=entry: e.config(show="" if e.cget("show") == "*" else "*"),
                )
                toggle_btn.grid(row=idx, column=2, padx=(4, 0), pady=4)

        right.columnconfigure(1, weight=1)

        btn_frame = ttk.Frame(right)
        btn_frame.grid(row=len(fields), column=0, columnspan=2, sticky="ew", pady=(14, 0))

        ttk.Button(btn_frame, text="Login & Aktifkan", command=lambda: self._authenticate(is_register=False)).pack(side="left", padx=(0, 6))
        ttk.Button(btn_frame, text="Register Akun Baru", command=lambda: self._authenticate(is_register=True)).pack(side="left", padx=(0, 6))
        ttk.Button(btn_frame, text="Tutup", command=self.destroy).pack(side="right")

    def _load_profiles(self) -> None:
        self.profiles = list_profiles(self.conn)
        self.profile_list.delete(0, tk.END)
        active_idx = None
        for idx, p in enumerate(self.profiles):
            prefix = "★ " if p["is_active"] else "  "
            self.profile_list.insert(tk.END, f"{prefix}{p['profile_name']} ({p['warehouse']})")
            if p["is_active"]:
                active_idx = idx
        if active_idx is not None:
            self.profile_list.selection_set(active_idx)
            self._populate_form(self.profiles[active_idx])

    def _populate_form(self, p: Dict[str, Any]) -> None:
        self.selected_profile_id = p["id"]
        self.var_profile_name.set(p["profile_name"])
        self.var_address.set(p["address"])
        self.var_address_key.set(p["address_key"])
        self.var_warehouse.set(p["warehouse"])
        self.var_warehouse_key.set(p["warehouse_key"])
        self.var_username.set(p["username"])
        self.var_password.set("")

    def _on_select_profile(self, event=None) -> None:
        sel = self.profile_list.curselection()
        if not sel:
            return
        self._populate_form(self.profiles[sel[0]])

    def _on_new_profile(self) -> None:
        self.selected_profile_id = None
        self.profile_list.selection_clear(0, tk.END)
        for var in (
            self.var_profile_name,
            self.var_address,
            self.var_address_key,
            self.var_warehouse,
            self.var_warehouse_key,
            self.var_username,
            self.var_password,
        ):
            var.set("")

    def _on_delete_profile(self) -> None:
        if self.selected_profile_id is None:
            return
        if not messagebox.askyesno("Hapus Profil", "Hapus profil server yang dipilih?", parent=self):
            return
        delete_profile(self.conn, self.selected_profile_id)
        self._on_new_profile()
        self._load_profiles()
        if self.on_profile_changed:
            self.on_profile_changed()

    def _authenticate(self, is_register: bool) -> None:
        name = self.var_profile_name.get().strip()
        addr = self.var_address.get().strip()
        addr_key = self.var_address_key.get().strip()
        wh = self.var_warehouse.get().strip()
        wh_key = self.var_warehouse_key.get().strip()
        user = self.var_username.get().strip()
        pwd = self.var_password.get()

        if not all([name, addr, addr_key, wh, wh_key, user, pwd]):
            messagebox.showwarning("Data Kurang", "Semua field termasuk password wajib diisi.", parent=self)
            return

        client = SyncClient(addr, addr_key)
        try:
            if is_register:
                res = client.register(wh, wh_key, user, pwd)
            else:
                res = client.login(wh, wh_key, user, pwd)
        except SyncClientError as exc:
            messagebox.showerror("Koneksi Gagal", str(exc), parent=self)
            return

        token = res.get("access_token")
        if self.selected_profile_id is None:
            pid = create_profile(self.conn, name, addr, addr_key, wh, wh_key, user, access_token=token, is_active=True)
        else:
            pid = self.selected_profile_id
            update_profile(self.conn, pid, name, addr, addr_key, wh, wh_key, user)
            set_active_profile(self.conn, pid)
            update_profile_sync_state(self.conn, pid, access_token=token)

        self._load_profiles()
        if self.on_profile_changed:
            self.on_profile_changed()
        messagebox.showinfo("Berhasil", f"Terhubung ke gudang {wh} sebagai {user}.", parent=self)
