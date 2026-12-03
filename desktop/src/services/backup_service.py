"""Database backup service utilizing SQLite Online Backup API."""

from datetime import datetime
import os
from pathlib import Path
import sqlite3
from typing import Any, Dict, Optional, Union


def get_backup_filename(timestamp: Optional[datetime] = None) -> str:
    """Generate standardized backup filename with date and time stamp.

    Format: kartu_stok_backup_YYYYMMDD_HHMMSS.db
    """
    ts = timestamp or datetime.now()
    return f"kartu_stok_backup_{ts.strftime('%Y%m%d_%H%M%S')}.db"


def format_file_size(size_bytes: int) -> str:
    """Format file size in bytes to a human-readable string (B, KB, MB)."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        kb = size_bytes / 1024
        return f"{kb:.1f} KB"
    else:
        mb = size_bytes / (1024 * 1024)
        return f"{mb:.2f} MB"


def backup_database(
    conn: sqlite3.Connection,
    target_dir: Union[str, Path],
    filename: Optional[str] = None,
) -> Dict[str, Any]:
    """Perform a consistent snapshot backup of the SQLite database.

    Uses the SQLite Online Backup API (`conn.backup`) to ensure an atomic,
    crash-safe copy of both main database and WAL logs without locking issues.

    Args:
        conn: Active source SQLite connection.
        target_dir: Directory where the backup file will be saved.
        filename: Optional explicit filename; defaults to timestamped name.

    Returns:
        Dict containing backup execution metadata.
    """
    dest_dir = Path(target_dir).resolve()
    dest_dir.mkdir(parents=True, exist_ok=True)

    file_name = filename.strip() if filename else get_backup_filename()
    dest_path = dest_dir / file_name

    # Connect to the destination database file and perform online backup
    dest_conn = sqlite3.connect(str(dest_path))
    try:
        with dest_conn:
            conn.backup(dest_conn)
    finally:
        dest_conn.close()

    file_size = dest_path.stat().st_size
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    return {
        "success": True,
        "file_name": file_name,
        "file_path": str(dest_path),
        "folder_path": str(dest_dir),
        "file_size": file_size,
        "file_size_formatted": format_file_size(file_size),
        "created_at": now_str,
    }
