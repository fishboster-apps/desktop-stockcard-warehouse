"""Stock Card Application main entrypoint."""

import os
import sys
import tkinter as tk
from tkinter import messagebox
from typing import Optional

# Ensure Tcl/Tk paths are configured properly for portable/Windows Python (dev environment only)
if not getattr(sys, "frozen", False):
    base_prefix = sys.base_prefix
    tcl_dir = os.path.join(base_prefix, "tcl", "tcl8.6")
    tk_dir = os.path.join(base_prefix, "tcl", "tk8.6")
    if os.path.exists(tcl_dir) and "TCL_LIBRARY" not in os.environ:
        os.environ["TCL_LIBRARY"] = tcl_dir
    if os.path.exists(tk_dir) and "TK_LIBRARY" not in os.environ:
        os.environ["TK_LIBRARY"] = tk_dir

# Set explicit Windows AppUserModelID so taskbar groups properly with app icon
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("stockcard.inventory.app.v1")
    except Exception:
        pass


from src.config import APP_NAME, get_db_path, get_resource_path
from src.db.connection import get_connection, init_db
from src.services.item_service import ItemService
from src.services.trans_service import TransactionService
from src.services.report_service import ReportService
from src.ui.main_window import MainWindow


def create_app(root: Optional[tk.Tk] = None) -> tk.Tk:
    """Initialize database and create root window with MainWindow attached."""
    # 1. Initialize SQLite database schema
    db_path = get_db_path()
    conn = get_connection(db_path)
    init_db(conn=conn)

    # 2. Initialize Service Layer
    item_service = ItemService(conn=conn)
    trans_service = TransactionService(conn=conn)
    report_service = ReportService(conn=conn)

    # 3. Create Root Tkinter Window
    if root is None:
        root = tk.Tk()
    root.title("Kartu Stok")

    # Set application icon (taskbar & titlebar)
    icon_file = get_resource_path("docs/app_icon.ico")
    if icon_file.exists():
        try:
            root.iconbitmap(default=str(icon_file))
        except Exception:
            pass
        try:
            root.iconbitmap(str(icon_file))
        except Exception:
            pass

    # Center window on screen
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    win_width = 1180
    win_height = 680
    x = max(0, (screen_width - win_width) // 2)
    y = max(0, (screen_height - win_height) // 2)
    root.geometry(f"{win_width}x{win_height}+{x}+{y}")

    # Attach Main Window Frame
    MainWindow(
        parent=root,
        item_service=item_service,
        trans_service=trans_service,
        report_service=report_service,
    )

    # Maximize window on launch (Full screen desktop mode)
    try:
        root.state("zoomed")
    except Exception:
        pass

    return root


def main() -> None:
    """Launch the Stock Card desktop application."""
    try:
        app = create_app()
        app.mainloop()
    except Exception as e:
        # Show fatal error dialog if Tkinter can be initialized, or print to stderr
        try:
            messagebox.showerror("Fatal Error", f"Aplikasi gagal dimulai:\n{e}")
        except Exception:
            print(f"FATAL ERROR: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
