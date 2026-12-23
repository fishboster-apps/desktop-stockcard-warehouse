"""Dialog for managing Mumble-style server connection profiles."""

import sqlite3
import tkinter as tk
from datetime import datetime, timezone
from tkinter import messagebox, ttk
from typing import Any, Callable, Dict, List, Optional

import qrcode
from PIL import ImageTk

from src.db.profile_repo import (
    create_profile,
    delete_profile,
    list_profiles,
    set_active_profile,
    update_profile,
    update_profile_auto_sync,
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
        self.geometry("740x490")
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
        self.var_auto_sync = tk.BooleanVar(value=False)

        self._build_ui()
        self._load_profiles()

    def _build_ui(self) -> None:
        container = ttk.Frame(self, padding=12)
        container.pack(fill="both", expand=True)

        # Left: Saved profiles list
        left = ttk.Frame(container, width=220)
        left.pack(side="left", fill="y", padx=(0, 14))
        left.pack_propagate(False)

        ttk.Label(left, text="Profil Tersimpan", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 6))
        self.profile_list = tk.Listbox(left, exportselection=False)
        self.profile_list.pack(fill="both", expand=True)
        self.profile_list.bind("<<ListboxSelect>>", self._on_select_profile)

        list_btns = ttk.Frame(left)
        list_btns.pack(fill="x", pady=(8, 0))
        ttk.Button(list_btns, text="+ Baru", style="Action.TButton", command=self._on_new_profile).pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.btn_delete_profile = ttk.Button(list_btns, text="Hapus", style="Action.TButton", command=self._on_delete_profile)
        self.btn_delete_profile.pack(side="left", fill="x", expand=True)

        # Right: Grouped Server & Warehouse Auth Form + Footer
        right = ttk.Frame(container)
        right.pack(side="left", fill="both", expand=True)

        # Footer (packed bottom-first for anti-cutoff)
        footer_wrap = ttk.Frame(right)
        footer_wrap.pack(side="bottom", fill="x")
        ttk.Separator(footer_wrap, orient="horizontal").pack(fill="x", pady=(8, 8))

        tools_frame = ttk.Frame(footer_wrap)
        tools_frame.pack(fill="x")
        self.btn_trash = ttk.Button(tools_frame, text="🗑 Arsip", style="Action.TButton", command=self._open_trash_dialog)
        self.btn_trash.pack(side="left", padx=(0, 6))
        self.btn_logs = ttk.Button(tools_frame, text="📜 Riwayat", style="Action.TButton", command=self._open_logs_dialog)
        self.btn_logs.pack(side="left", padx=(0, 6))
        self.btn_users = ttk.Button(tools_frame, text="👥 Pengguna", style="Action.TButton", command=self._open_users_dialog)
        self.btn_users.pack(side="left", padx=(0, 6))
        self.btn_open_web = ttk.Button(tools_frame, text="🌐 Buka Web", style="Action.TButton", command=self._open_web_pairing_dialog)
        self.btn_open_web.pack(side="left")
        ttk.Button(tools_frame, text="Tutup", style="Action.TButton", command=self.destroy).pack(side="right")

        # Group 1: Koneksi Server
        srv_frame = ttk.LabelFrame(right, text="Koneksi Server", padding=(10, 6))
        srv_frame.pack(fill="x", pady=(0, 8))
        self._build_field_group(
            srv_frame,
            [
                ("Nama Profil", self.var_profile_name, False),
                ("Address (URL / IP:Port)", self.var_address, False),
                ("Address Key", self.var_address_key, True),
            ],
        )

        # Group 2: Gudang & Akun
        wh_frame = ttk.LabelFrame(right, text="Gudang & Akun", padding=(10, 6))
        wh_frame.pack(fill="x", pady=(0, 10))
        self._build_field_group(
            wh_frame,
            [
                ("Warehouse (Kode Gudang)", self.var_warehouse, False),
                ("Warehouse Key", self.var_warehouse_key, True),
                ("Username", self.var_username, False),
                ("Password", self.var_password, True),
            ],
        )

        # Auto-Sync Option (v5)
        self.chk_auto_sync = ttk.Checkbutton(
            right,
            text="Auto-Sync saat simpan (Push + Pull)",
            variable=self.var_auto_sync,
            command=self._on_toggle_auto_sync,
        )
        self.chk_auto_sync.pack(anchor="w", pady=(0, 8))

        # Auth Action Buttons
        btn_frame = ttk.Frame(right)
        btn_frame.pack(fill="x")
        self.btn_login = ttk.Button(btn_frame, text="Login & Aktifkan", style="AccentIn.TButton", command=lambda: self._authenticate(is_register=False))
        self.btn_login.pack(side="left", padx=(0, 8))
        self.btn_register = ttk.Button(btn_frame, text="Register Akun Baru", style="Action.TButton", command=lambda: self._authenticate(is_register=True))
        self.btn_register.pack(side="left")

        self._update_warehouse_tools_state()

    def _build_field_group(self, parent: ttk.Frame, fields: List[tuple[str, tk.StringVar, bool]]) -> None:
        parent.columnconfigure(1, weight=1)
        for idx, (label, var, is_secret) in enumerate(fields):
            ttk.Label(parent, text=label, width=22).grid(row=idx, column=0, sticky="w", pady=3, padx=(0, 8))
            entry = ttk.Entry(parent, textvariable=var, show="*" if is_secret else "")
            entry.grid(row=idx, column=1, sticky="ew", pady=3)
            if is_secret:
                toggle_btn = ttk.Button(
                    parent,
                    text="👁",
                    width=3,
                    command=lambda e=entry: e.config(show="" if e.cget("show") == "*" else "*"),
                )
                toggle_btn.grid(row=idx, column=2, padx=(4, 0), pady=3)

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
        self.var_password.set(p.get("password") or "")
        self.var_auto_sync.set(bool(p.get("auto_sync_on_save", 0)))
        self._update_warehouse_tools_state()

    def _on_select_profile(self, event=None) -> None:
        sel = self.profile_list.curselection()
        if not sel:
            return
        self._populate_form(self.profiles[sel[0]])

    def _on_new_profile(self) -> None:
        self.selected_profile_id = None
        self.profile_list.selection_clear(0, tk.END)
        self.var_auto_sync.set(False)
        self._update_warehouse_tools_state()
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

        if is_register:
            if not messagebox.askyesno(
                "Konfirmasi Register",
                f"Daftarkan akun baru '{user}' pada gudang '{wh}'?",
                parent=self,
            ):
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
        auto_sync_val = bool(self.var_auto_sync.get())
        if self.selected_profile_id is None:
            pid = create_profile(
                self.conn,
                name,
                addr,
                addr_key,
                wh,
                wh_key,
                user,
                access_token=token,
                is_active=True,
                auto_sync_on_save=auto_sync_val,
                password=pwd,
            )
        else:
            pid = self.selected_profile_id
            update_profile(
                self.conn,
                pid,
                name,
                addr,
                addr_key,
                wh,
                wh_key,
                user,
                auto_sync_on_save=auto_sync_val,
                password=pwd,
            )
            set_active_profile(self.conn, pid)
            update_profile_sync_state(self.conn, pid, access_token=token)

        self._load_profiles()
        if self.on_profile_changed:
            self.on_profile_changed()
        self._update_warehouse_tools_state()
        messagebox.showinfo("Berhasil", f"Terhubung ke gudang {wh} sebagai {user}.", parent=self)

    def _get_selected_connected_profile(self) -> Optional[Dict[str, Any]]:
        if self.selected_profile_id is None:
            return None
        for p in self.profiles:
            if p["id"] == self.selected_profile_id and p.get("access_token"):
                return p
        return None

    def _on_toggle_auto_sync(self) -> None:
        profile = self._get_selected_connected_profile()
        if not profile:
            return
        enabled = bool(self.var_auto_sync.get())
        update_profile_auto_sync(self.conn, profile["id"], enabled)
        profile["auto_sync_on_save"] = 1 if enabled else 0
        if self.on_profile_changed:
            self.on_profile_changed()

    def _update_warehouse_tools_state(self) -> None:
        del_state = "normal" if self.selected_profile_id is not None else "disabled"
        if hasattr(self, "btn_delete_profile"):
            self.btn_delete_profile.config(state=del_state)

        connected = self._get_selected_connected_profile() is not None
        state = "normal" if connected else "disabled"
        if hasattr(self, "chk_auto_sync"):
            self.chk_auto_sync.config(state=state)
        if hasattr(self, "btn_trash"):
            self.btn_trash.config(state=state)
        if hasattr(self, "btn_logs"):
            self.btn_logs.config(state=state)
        if hasattr(self, "btn_users"):
            self.btn_users.config(state=state)
        if hasattr(self, "btn_open_web"):
            self.btn_open_web.config(state=state)
        if hasattr(self, "btn_login"):
            self.btn_login.config(text="Login Ulang" if self.selected_profile_id is not None else "Login & Aktifkan")
        if hasattr(self, "btn_register"):
            self.btn_register.config(state="disabled" if connected else "normal")

    def _open_trash_dialog(self) -> None:
        profile = self._get_selected_connected_profile()
        if not profile:
            return
        client = SyncClient(profile["address"], profile["address_key"], access_token=profile["access_token"])
        try:
            data = client.get_warehouse_trash()
        except SyncClientError as exc:
            messagebox.showerror("Gagal Memuat Arsip", str(exc), parent=self)
            return

        win = tk.Toplevel(self)
        win.title(f"Arsip Data Terhapus — {profile['warehouse']}")
        win.geometry("560x360")
        win.transient(self)
        win.grab_set()

        listbox = tk.Listbox(win, font=("Segoe UI", 9))
        listbox.pack(fill="both", expand=True, padx=10, pady=(10, 6))

        entries: List[tuple[str, str]] = []
        for it in data.get("items", []):
            entries.append(("item", it["uuid"]))
            listbox.insert(tk.END, f"[Barang] {it.get('code') or '-'} | {it['name']} (hapus: {str(it.get('deleted_at', ''))[:16]})")
        for tr in data.get("transactions", []):
            entries.append(("transaction", tr["uuid"]))
            listbox.insert(tk.END, f"[Transaksi] {tr['date']} | {tr['description']} (hapus: {str(tr.get('deleted_at', ''))[:16]})")

        if not entries:
            listbox.insert(tk.END, "Tidak ada data terhapus di server.")

        def _restore() -> None:
            sel = listbox.curselection()
            if not sel or not entries:
                return
            rtype, ruuid = entries[sel[0]]
            try:
                client.restore_warehouse_record(rtype, ruuid)
            except SyncClientError as exc:
                messagebox.showerror("Gagal Pulihkan", str(exc), parent=win)
                return
            messagebox.showinfo("Berhasil", "Data dipulihkan di server. Klik Sync untuk mengunduh ke komputer ini.", parent=win)
            win.destroy()

        btn_bar = ttk.Frame(win, padding=(10, 0, 10, 10))
        btn_bar.pack(fill="x")
        ttk.Button(btn_bar, text="Pulihkan Terpilih", command=_restore).pack(side="left")
        ttk.Button(btn_bar, text="Tutup", command=win.destroy).pack(side="right")

    def _open_logs_dialog(self) -> None:
        profile = self._get_selected_connected_profile()
        if not profile:
            return
        client = SyncClient(profile["address"], profile["address_key"], access_token=profile["access_token"])
        try:
            data = client.get_warehouse_logs(limit=50)
        except SyncClientError as exc:
            messagebox.showerror("Gagal Memuat Log", str(exc), parent=self)
            return

        win = tk.Toplevel(self)
        win.title(f"Riwayat Aktivitas — {profile['warehouse']}")
        win.geometry("600x360")
        win.transient(self)
        win.grab_set()

        listbox = tk.Listbox(win, font=("Segoe UI", 9))
        listbox.pack(fill="both", expand=True, padx=10, pady=(10, 6))

        logs = data.get("logs", [])
        if not logs:
            listbox.insert(tk.END, "Belum ada riwayat aktivitas.")
        for lg in logs:
            ts = str(lg.get("created_at", ""))[:19].replace("T", " ")
            listbox.insert(tk.END, f"{ts} | {lg.get('username', '-')} | {lg.get('summary', '')}")

        ttk.Button(win, text="Tutup", command=win.destroy).pack(pady=(0, 10))

    def _open_users_dialog(self) -> None:
        profile = self._get_selected_connected_profile()
        if not profile:
            return
        client = SyncClient(profile["address"], profile["address_key"], access_token=profile["access_token"])
        try:
            data = client.get_warehouse_users()
        except SyncClientError as exc:
            messagebox.showerror("Gagal Memuat Pengguna", str(exc), parent=self)
            return

        dlg = tk.Toplevel(self)
        dlg.title(f"Pengguna Gudang — {profile['warehouse']}")
        dlg.geometry("560x360")
        dlg.transient(self)
        dlg.grab_set()
        dlg.bind("<Escape>", lambda _e: dlg.destroy())

        wrap = ttk.Frame(dlg, padding=12)
        wrap.pack(fill="both", expand=True)

        footer = ttk.Frame(wrap)
        footer.pack(side="bottom", fill="x", pady=(8, 0))
        ttk.Button(footer, text="Tutup", style="Action.TButton", command=dlg.destroy).pack(side="right")

        tree = ttk.Treeview(
            wrap,
            columns=("username", "tokens", "web", "created"),
            show="headings",
        )
        tree.heading("username", text="Username")
        tree.heading("tokens", text="Token Desktop")
        tree.heading("web", text="Sesi Web")
        tree.heading("created", text="Terdaftar")

        tree.column("username", width=160, anchor="w")
        tree.column("tokens", width=105, anchor="center")
        tree.column("web", width=95, anchor="center")
        tree.column("created", width=140, anchor="center")

        for u in data.get("users", []):
            created = str(u.get("created_at") or "")[:10] or "-"
            tree.insert(
                "",
                "end",
                values=(
                    u.get("username", "-"),
                    int(u.get("active_tokens_count", 0)),
                    int(u.get("active_web_sessions_count", 0)),
                    created,
                ),
            )
        tree.pack(fill="both", expand=True)

    def _open_web_pairing_dialog(self) -> None:
        profile = self._get_selected_connected_profile()
        if not profile:
            return
        client = SyncClient(profile["address"], profile["address_key"], access_token=profile["access_token"])
        WebPairingDialog(self, client, profile["warehouse"])


class WebPairingDialog(tk.Toplevel):
    """Modal dialog for generating 1-time QR web pairing links and managing active web sessions."""

    def __init__(self, parent: tk.Misc, client: SyncClient, warehouse_code: str) -> None:
        super().__init__(parent)
        self.client = client
        self.warehouse_code = warehouse_code
        self.pairing_url: str = ""
        self.expires_at: Optional[datetime] = None
        self.sessions: List[Dict[str, Any]] = []
        self._qr_photo: Optional[ImageTk.PhotoImage] = None
        self._timer_id: Optional[str] = None

        self.title(f"Buka Web (PWA Mobile) — {warehouse_code}")
        self.geometry("460x560")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_ui()
        self._generate_qr()
        self._load_sessions()

    def _build_ui(self) -> None:
        container = ttk.Frame(self, padding=14)
        container.pack(fill="both", expand=True)

        # Footer (packed bottom-first for anti-cutoff)
        footer_wrap = ttk.Frame(container)
        footer_wrap.pack(side="bottom", fill="x")
        ttk.Separator(footer_wrap, orient="horizontal").pack(fill="x", pady=(8, 8))
        ttk.Button(footer_wrap, text="Tutup", style="Action.TButton", command=self._on_close).pack(side="right")

        # Group 1: QR Code
        qr_frame = ttk.LabelFrame(container, text="Pindai QR Code dari HP", padding=(10, 8))
        qr_frame.pack(fill="x", pady=(0, 10))

        self.qr_label = ttk.Label(qr_frame, text="Membuat QR Code...", anchor="center")
        self.qr_label.pack(pady=(4, 6))

        self.lbl_expiry = ttk.Label(qr_frame, text="Berlaku 05:00 • 1x pakai", font=("Segoe UI", 9), foreground="#555555")
        self.lbl_expiry.pack(pady=(0, 8))

        qr_btn_row = ttk.Frame(qr_frame)
        qr_btn_row.pack(fill="x")

        self.btn_copy = ttk.Button(qr_btn_row, text="Salin Link URL", style="Action.TButton", command=self._copy_link)
        self.btn_copy.pack(side="left", fill="x", expand=True, padx=(0, 6))

        self.btn_refresh_qr = ttk.Button(qr_btn_row, text="Buat QR Baru", style="Action.TButton", command=self._generate_qr)
        self.btn_refresh_qr.pack(side="left", fill="x", expand=True)

        # Group 2: Sesi Web Aktif
        sess_frame = ttk.LabelFrame(container, text="Sesi Web Aktif", padding=(10, 8))
        sess_frame.pack(fill="both", expand=True)

        self.session_list = tk.Listbox(sess_frame, height=5, font=("Segoe UI", 9), exportselection=False)
        self.session_list.pack(fill="both", expand=True)
        self.session_list.bind("<<ListboxSelect>>", lambda _e: self._update_session_buttons_state())

        sess_btn_row = ttk.Frame(sess_frame, padding=(0, 8, 0, 0))
        sess_btn_row.pack(fill="x")

        self.btn_revoke_one = ttk.Button(sess_btn_row, text="Putuskan Terpilih", style="Action.TButton", command=self._revoke_selected)
        self.btn_revoke_one.pack(side="left", padx=(0, 6))
        self.btn_revoke_all = ttk.Button(sess_btn_row, text="Putuskan Semua Sesi Web", style="Action.TButton", command=self._revoke_all)
        self.btn_revoke_all.pack(side="left")
        self._update_session_buttons_state()

    def _generate_qr(self) -> None:
        try:
            data = self.client.create_web_pairing_token()
        except SyncClientError as exc:
            messagebox.showerror("Gagal Membuat QR", str(exc), parent=self)
            return

        self.pairing_url = str(data.get("pairing_url", ""))
        raw_exp = str(data.get("expires_at", ""))
        try:
            self.expires_at = datetime.fromisoformat(raw_exp.replace("Z", "+00:00"))
        except ValueError:
            self.expires_at = None

        img = qrcode.make(self.pairing_url).resize((200, 200))
        self._qr_photo = ImageTk.PhotoImage(img)
        self.qr_label.config(image=self._qr_photo, text="")
        self.btn_copy.config(state="normal", text="Salin Link URL")
        self._tick_countdown()

    def _tick_countdown(self) -> None:
        if self._timer_id:
            self.after_cancel(self._timer_id)
            self._timer_id = None

        if not self.expires_at:
            return

        remaining = int((self.expires_at - datetime.now(timezone.utc)).total_seconds())
        if remaining <= 0:
            self.lbl_expiry.config(text="QR kedaluwarsa — klik Buat QR Baru", foreground="#B91C1C")
            self.btn_copy.config(state="disabled")
            return

        mins, secs = divmod(remaining, 60)
        self.lbl_expiry.config(text=f"Berlaku {mins:02d}:{secs:02d} • 1x pakai", foreground="#555555")
        self._timer_id = self.after(1000, self._tick_countdown)

    def _copy_link(self) -> None:
        if not self.pairing_url:
            return
        self.clipboard_clear()
        self.clipboard_append(self.pairing_url)
        self.btn_copy.config(text="Tersalin!")
        self.after(2000, lambda: self.btn_copy.winfo_exists() and self.btn_copy.config(text="Salin Link URL"))

    def _load_sessions(self) -> None:
        try:
            data = self.client.list_web_sessions()
        except SyncClientError:
            return

        self.sessions = data.get("sessions", [])
        self.session_list.delete(0, tk.END)
        if not self.sessions:
            self.session_list.insert(tk.END, "Belum ada perangkat web yang terhubung.")
            self._update_session_buttons_state()
            return

        for s in self.sessions:
            last_active = str(s.get("last_active_at", ""))[:16].replace("T", " ")
            label = str(s.get("device_label", "Perangkat Web"))[:45]
            self.session_list.insert(tk.END, f"{label}  (aktif: {last_active})")

        self._update_session_buttons_state()

    def _update_session_buttons_state(self) -> None:
        has_sessions = len(self.sessions) > 0
        has_selection = bool(self.session_list.curselection()) if has_sessions else False
        if hasattr(self, "btn_revoke_all"):
            self.btn_revoke_all.config(state="normal" if has_sessions else "disabled")
        if hasattr(self, "btn_revoke_one"):
            self.btn_revoke_one.config(state="normal" if has_selection else "disabled")

    def _revoke_selected(self) -> None:
        sel = self.session_list.curselection()
        if not sel or not self.sessions:
            return
        session_id = int(self.sessions[sel[0]]["id"])
        try:
            self.client.revoke_web_session(session_id)
        except SyncClientError as exc:
            messagebox.showerror("Gagal Memutuskan Sesi", str(exc), parent=self)
            return
        self._load_sessions()

    def _revoke_all(self) -> None:
        if not self.sessions:
            return
        if not messagebox.askyesno("Konfirmasi", "Putuskan semua sesi web aktif untuk gudang ini?", parent=self):
            return
        try:
            self.client.revoke_all_web_sessions()
        except SyncClientError as exc:
            messagebox.showerror("Gagal Memutuskan Sesi", str(exc), parent=self)
            return
        self._load_sessions()

    def _on_close(self) -> None:
        if self._timer_id:
            self.after_cancel(self._timer_id)
            self._timer_id = None
        self.destroy()
