"""SQLite persistence and deterministic spend queries."""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "spend_assistant.db"


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize():
    with connect() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_file TEXT UNIQUE NOT NULL,
            vendor TEXT,
            invoice_date TEXT,
            amount TEXT,
            currency TEXT,
            invoice_number TEXT,
            description TEXT,
            raw_date TEXT,
            raw_currency TEXT,
            warnings TEXT,
            raw_text TEXT NOT NULL
        )""")


def save_records(records):
    with connect() as conn:
        for r in records:
            conn.execute("""INSERT INTO invoices
                (source_file,vendor,invoice_date,amount,currency,invoice_number,description,raw_date,raw_currency,warnings,raw_text)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(source_file) DO UPDATE SET
                vendor=excluded.vendor, invoice_date=excluded.invoice_date, amount=excluded.amount,
                currency=excluded.currency, invoice_number=excluded.invoice_number, description=excluded.description,
                raw_date=excluded.raw_date, raw_currency=excluded.raw_currency,
                warnings=excluded.warnings, raw_text=excluded.raw_text""",
                (r["source_file"], r["vendor"], r["invoice_date"], r["amount"], r["currency"],
                 r["invoice_number"], r["description"], r["raw_date"], r["raw_currency"],
                 " | ".join(r["warnings"]), r["raw_text"]))


def all_records():
    with connect() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM invoices ORDER BY invoice_date, source_file")]


def spend_for_vendor(vendor, year):
    with connect() as conn:
        rows = conn.execute("""SELECT * FROM invoices WHERE lower(vendor)=lower(?)
            AND substr(invoice_date,1,4)=? ORDER BY invoice_date""", (vendor, str(year))).fetchall()
    return [dict(r) for r in rows]


def search_records(term):
    like = f"%{term}%"
    with connect() as conn:
        rows = conn.execute("""SELECT * FROM invoices WHERE vendor LIKE ? OR description LIKE ?
            OR invoice_number LIKE ? OR source_file LIKE ? ORDER BY invoice_date""", (like, like, like, like)).fetchall()
    return [dict(r) for r in rows]


def get_duplicates():
    rows = all_records()
    pairs = []
    for i, a in enumerate(rows):
        if not a.get("amount") or not a.get("currency"):
            continue
        for b in rows[i+1:]:
            same_vendor = (a.get("vendor") or "").strip().lower() == (b.get("vendor") or "").strip().lower()
            same_amount = a["amount"] == b.get("amount") and a["currency"] == b.get("currency")
            same_invoice = bool(a.get("invoice_number") and a["invoice_number"] == b.get("invoice_number"))
            if same_vendor and same_amount and (same_invoice or (a.get("description") or "").lower() == (b.get("description") or "").lower()):
                pairs.append((a, b, "Same vendor, amount, currency and invoice number/description"))
    return pairs
