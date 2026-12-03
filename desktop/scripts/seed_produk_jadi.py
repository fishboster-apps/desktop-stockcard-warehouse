"""Seeder script to import Finished Goods (Produk Jadi) from docs/PRODUK-JADI.xlsx."""

import argparse
from collections import Counter
import datetime
from pathlib import Path
import sqlite3
import sys
from typing import Any, Dict, List, Optional, Tuple

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import openpyxl
from src.config import get_db_path
from src.db.connection import get_connection, init_db
import src.db.trans_repo as trans_repo


def normalize_batch(val: Any) -> Optional[str]:
    """Normalize batch value to clean string."""
    if val is None:
        return None
    if isinstance(val, float):
        if val.is_integer():
            return str(int(val))
        return str(val).strip()
    s = str(val).strip()
    return s if s else None


def format_date(val: Any) -> Optional[str]:
    """Format excel date cell into YYYY-MM-DD string."""
    if val is None:
        return None
    if isinstance(val, (datetime.datetime, datetime.date)):
        return val.strftime("%Y-%m-%d")
    s = str(val).strip()
    if not s:
        return None
    # Try parsing common formats
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return s


def infer_unit(item_name: str, sheet_name: str, default_unit: str = "Bag") -> str:
    """Infer realistic packaging unit based on product name and volume."""
    s = f"{sheet_name} {item_name}".lower()
    if "5lt" in s or "5 lt" in s or "5 liter" in s:
        return "Jerigen"
    if "ml" in s or "1lt" in s or "1 lt" in s or "liquid" in s:
        return "Botol"
    return default_unit.strip() if default_unit else "Bag"


def parse_sheet_data(
    ws: openpyxl.worksheet.worksheet.Worksheet,
    default_unit: str = "Bag",
) -> Dict[str, Any]:
    """Parse a single product sheet into item info and transaction list.

    Row 1: Product Name in A1
    Row 2: Header ['TANGGAL', 'KETERANGAN', 'DISTRIBUSI', 'BATCH', 'MASUK', 'KELUAR', 'SISA']
    Row 3..N: Transaction entries
    """
    sheet_name = ws.title.strip()
    raw_title = ws.cell(1, 1).value
    item_name = str(raw_title).strip() if raw_title else sheet_name
    item_code = sheet_name
    unit_val = infer_unit(item_name, sheet_name, default_unit=default_unit)

    transactions: List[Dict[str, Any]] = []
    skipped_rows: List[Tuple[int, str, List[Any]]] = []

    last_date: Optional[str] = None
    last_desc: Optional[str] = None
    last_dist: Optional[str] = None
    last_excel_sisa: Optional[float] = None

    for row_idx in range(3, ws.max_row + 1):
        vals = [ws.cell(row_idx, col_idx).value for col_idx in range(1, 8)]
        if not any(vals):
            continue

        raw_date, raw_desc, raw_dist, raw_batch, raw_in, raw_out, raw_sisa = vals

        date_str = format_date(raw_date)
        if not date_str and last_date:
            date_str = last_date

        desc = str(raw_desc).strip() if raw_desc is not None and str(raw_desc).strip() else None
        if not desc and last_desc:
            desc = last_desc

        dist = str(raw_dist).strip() if raw_dist is not None and str(raw_dist).strip() else None
        if not dist and last_dist:
            dist = last_dist

        batch = normalize_batch(raw_batch)

        try:
            in_qty = float(raw_in or 0.0)
        except (ValueError, TypeError):
            in_qty = 0.0

        try:
            out_qty = float(raw_out or 0.0)
        except (ValueError, TypeError):
            out_qty = 0.0

        # Handle initial balance recorded only in SISA (e.g. Row 3 in VIT.B-100GR)
        if in_qty == 0.0 and out_qty == 0.0 and raw_sisa is not None:
            try:
                sisa_val = float(raw_sisa)
                if sisa_val > 0 and desc and "sisa" in desc.lower():
                    in_qty = sisa_val
            except (ValueError, TypeError):
                pass

        if (in_qty <= 0 and out_qty <= 0) or (in_qty > 0 and out_qty > 0):
            skipped_rows.append((row_idx, f"Invalid in/out qty (in={in_qty}, out={out_qty})", vals))
            continue

        if not date_str:
            skipped_rows.append((row_idx, "Missing or invalid date", vals))
            continue

        if not desc:
            desc = "Penyesuaian Stok"

        last_date = date_str
        last_desc = desc
        last_dist = dist

        if raw_sisa is not None:
            try:
                last_excel_sisa = float(raw_sisa)
            except (ValueError, TypeError):
                pass

        transactions.append({
            "date": date_str,
            "description": desc,
            "distribution": dist,
            "exp": None,  # Expired date is only for RAW_MATERIAL
            "batch_no": batch,
            "notes": None,
            "in_qty": in_qty,
            "out_qty": out_qty,
        })

    return {
        "item": {
            "type": "FINISHED_GOODS",
            "code": item_code,
            "name": item_name,
            "unit": unit_val,
        },
        "transactions": transactions,
        "skipped_rows": skipped_rows,
        "last_excel_sisa": last_excel_sisa,
    }


def import_sheet_data(
    conn: sqlite3.Connection,
    sheet_data: Dict[str, Any],
    replace: bool = False,
    append: bool = False,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Insert or replace item and its transactions in the database."""
    item_info = sheet_data["item"]
    transactions = sheet_data["transactions"]

    cursor = conn.cursor()

    # Check if item exists by code or name
    cursor.execute(
        """
        SELECT id, code, name, unit FROM items 
        WHERE type = 'FINISHED_GOODS' AND (code = ? OR name = ?)
        """,
        (item_info["code"], item_info["name"]),
    )
    existing_item = cursor.fetchone()

    if existing_item and not replace and not append and not dry_run:
        raise ValueError(
            f"Item dengan kode '{item_info['code']}' atau nama '{item_info['name']}' "
            f"sudah ada (ID: {existing_item['id']}). Gunakan --replace untuk menimpa data atau --append untuk menambah transaksi."
        )

    if dry_run:
        total_in = sum(t["in_qty"] for t in transactions)
        total_out = sum(t["out_qty"] for t in transactions)
        return {
            "status": "dry_run",
            "item_id": existing_item["id"] if existing_item else None,
            "code": item_info["code"],
            "name": item_info["name"],
            "unit": item_info["unit"],
            "transactions_count": len(transactions),
            "total_in": total_in,
            "total_out": total_out,
            "final_balance": total_in - total_out,
            "skipped_count": len(sheet_data["skipped_rows"]),
        }

    with conn:
        if existing_item:
            item_id = existing_item["id"]
            if replace:
                # Update attributes
                cursor.execute(
                    """
                    UPDATE items 
                    SET code = ?, name = ?, unit = ?
                    WHERE id = ?
                    """,
                    (item_info["code"], item_info["name"], item_info["unit"], item_id),
                )
                # Remove previous transactions for this item
                cursor.execute("DELETE FROM transactions WHERE item_id = ?", (item_id,))
                rows_to_insert = [dict(t, item_id=item_id) for t in transactions]
                if rows_to_insert:
                    trans_repo.create_transactions_bulk(conn, rows_to_insert)
                action_str = "replaced"
            else:
                # append mode: only insert transactions not already present (multiset precision)
                cursor.execute(
                    """
                    SELECT date, description, distribution, batch_no, in_qty, out_qty 
                    FROM transactions WHERE item_id = ?
                    """,
                    (item_id,),
                )
                existing_counts = Counter()
                for row in cursor.fetchall():
                    key = (
                        str(row[0]),
                        str(row[1] or "").strip(),
                        str(row[2] or "").strip(),
                        str(row[3] or "").strip(),
                        float(row[4] or 0.0),
                        float(row[5] or 0.0),
                    )
                    existing_counts[key] += 1

                rows_to_insert = []
                for t in transactions:
                    key = (
                        str(t["date"]),
                        str(t["description"] or "").strip(),
                        str(t["distribution"] or "").strip(),
                        str(t["batch_no"] or "").strip(),
                        float(t["in_qty"] or 0.0),
                        float(t["out_qty"] or 0.0),
                    )
                    if existing_counts[key] > 0:
                        existing_counts[key] -= 1
                    else:
                        rows_to_insert.append(dict(t, item_id=item_id))

                if rows_to_insert:
                    trans_repo.create_transactions_bulk(conn, rows_to_insert)
                action_str = f"appended ({len(rows_to_insert)} baris baru)"
        else:
            cursor.execute(
                """
                INSERT INTO items (type, code, name, unit)
                VALUES (?, ?, ?, ?)
                """,
                (item_info["type"], item_info["code"], item_info["name"], item_info["unit"]),
            )
            item_id = cursor.lastrowid
            rows_to_insert = [dict(t, item_id=item_id) for t in transactions]
            if rows_to_insert:
                trans_repo.create_transactions_bulk(conn, rows_to_insert)
            action_str = "created"

    # Compute final balance from database
    cursor.execute("SELECT sum(in_qty), sum(out_qty) FROM transactions WHERE item_id = ?", (item_id,))
    sum_row = cursor.fetchone()
    tot_in = float(sum_row[0] or 0.0)
    tot_out = float(sum_row[1] or 0.0)
    final_balance = tot_in - tot_out

    return {
        "status": "imported",
        "action": action_str,
        "item_id": item_id,
        "code": existing_item["code"] if existing_item else item_info["code"],
        "name": existing_item["name"] if existing_item else item_info["name"],
        "unit": existing_item["unit"] if existing_item else item_info["unit"],
        "transactions_count": len(rows_to_insert),
        "total_in": tot_in,
        "total_out": tot_out,
        "final_balance": final_balance,
        "skipped_count": len(sheet_data["skipped_rows"]),
    }


def seed(
    excel_path: Path,
    sheet_name: Optional[str] = "AERO2-100GR",
    all_sheets: bool = False,
    code: Optional[str] = None,
    unit: str = "Bag",
    db_path: Optional[Path] = None,
    replace: bool = False,
    append: bool = False,
    dry_run: bool = False,
) -> List[Dict[str, Any]]:
    """Execute seeding from Excel file."""
    if not excel_path.exists():
        raise FileNotFoundError(f"File Excel tidak ditemukan: {excel_path}")

    print(f"Memuat workbook: {excel_path} ...")
    wb = openpyxl.load_workbook(str(excel_path), data_only=True)

    target_sheets: List[str] = []
    if all_sheets:
        target_sheets = wb.sheetnames
    elif code:
        code_upper = code.strip().upper()
        exact = [s for s in wb.sheetnames if s.strip().upper() == code_upper]
        if exact:
            target_sheets = exact
        else:
            matching = [s for s in wb.sheetnames if code_upper in s.strip().upper()]
            if matching:
                target_sheets = matching
            else:
                raise ValueError(
                    f"Tidak ada sheet yang cocok dengan code/pencarian '{code}'. Sheet tersedia: {wb.sheetnames}"
                )
    else:
        if not sheet_name:
            sheet_name = "AERO2-100GR"
        if sheet_name not in wb.sheetnames:
            matched = [s for s in wb.sheetnames if s.strip().upper() == sheet_name.strip().upper()]
            if matched:
                sheet_name = matched[0]
            else:
                raise ValueError(
                    f"Sheet '{sheet_name}' tidak ditemukan di workbook. Sheet tersedia: {wb.sheetnames}"
                )
        target_sheets = [sheet_name]

    conn = get_connection(db_path)
    init_db(conn)

    results: List[Dict[str, Any]] = []

    print(f"Memulai proses import ({len(target_sheets)} sheet)... Mode Dry-Run: {dry_run}, Replace: {replace}, Append: {append}")
    for name in target_sheets:
        ws = wb[name]
        data = parse_sheet_data(ws, default_unit=unit)
        result = import_sheet_data(conn, data, replace=replace, append=append, dry_run=dry_run)
        results.append(result)

        action_str = result.get("action", result.get("status"))
        print(
            f"  -> Sheet: {name:15} | Item ID: {result['item_id']} | "
            f"Kode: {result['code']} | Nama: '{result['name']}' | "
            f"Satuan: {result['unit']} | Transaksi Ditambah: {result['transactions_count']} baris | "
            f"Saldo Akhir: {result['final_balance']:g} | Aksi: {action_str}"
        )
        if data["skipped_rows"]:
            for r_idx, reason, vals in data["skipped_rows"]:
                print(f"     [Dilewati] Baris {r_idx}: {reason}")

    conn.close()
    return results

    conn.close()
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Seeder Produk Jadi dari file Excel.")
    parser.add_argument(
        "--file",
        type=Path,
        default=PROJECT_ROOT / "docs" / "PRODUK-JADI.xlsx",
        help="Path ke file Excel (default: docs/PRODUK-JADI.xlsx)",
    )
    parser.add_argument(
        "--sheet",
        type=str,
        default="AERO2-100GR",
        help="Nama sheet yang akan diimpor (default: AERO2-100GR)",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Impor seluruh sheet yang ada di workbook.",
    )
    parser.add_argument(
        "--unit",
        type=str,
        default="Bag",
        help="Satuan item (default: Bag)",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=None,
        help="Path custom database SQLite (default: kartu_stok.db)",
    )
    parser.add_argument(
        "--code",
        type=str,
        default=None,
        help="Kode atau nama item untuk mencari sheet (misal: A.ENZYM atau A.ENZYM-500GR).",
    )
    parser.add_argument(
        "--append",
        action="store_true",
        help="Tambahkan transaksi baru ke item yang sudah ada tanpa menghapus data sebelumnya.",
    )
    parser.add_argument(
        "--replace",
        action="store_true",
        help="Timpa item dan transaksi jika item sudah ada di database.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulasi parsing dan validasi data tanpa mengubah database.",
    )

    args = parser.parse_args()

    try:
        results = seed(
            excel_path=args.file,
            sheet_name=args.sheet if not args.code else None,
            all_sheets=args.all,
            code=args.code,
            unit=args.unit,
            db_path=args.db,
            replace=args.replace,
            append=args.append,
            dry_run=args.dry_run,
        )
        print(f"\nSelesai! Berhasil memproses {len(results)} sheet produk.")
    except Exception as exc:
        print(f"\n[ERROR] Gagal menjalankan seeder: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
