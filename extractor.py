"""Extract and normalize fictional invoice records from text files."""
from pathlib import Path
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation


def _field(text: str, name: str):
    match = re.search(rf"(?im)^\s*{re.escape(name)}\s*:\s*(.*?)\s*$", text)
    return match.group(1).strip() if match else None


def _parse_date(value):
    if not value:
        return None, "Missing invoice date"
    formats = ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%b-%Y", "%d %B %Y")
    for fmt in formats:
        try:
            return datetime.strptime(value, fmt).date().isoformat(), None
        except ValueError:
            pass
    return None, f"Unrecognized date format: {value}"


def _parse_amount(value):
    if not value:
        return None, "Missing amount"
    cleaned = value.replace(",", "").strip()
    cleaned = re.sub(r"[^0-9.\-]", "", cleaned)
    try:
        return str(Decimal(cleaned).quantize(Decimal("0.01"))), None
    except (InvalidOperation, ValueError):
        return None, f"Invalid amount: {value}"


def _parse_currency(value):
    if not value:
        return None, "Missing currency"
    raw = value.strip().upper()
    compact = raw.replace(" ", "")
    aliases = {"£": "GBP", "$": "USD", "€": "EUR", "USD": "USD", "US$": "USD", "GBP": "GBP", "EUR": "EUR"}
    currency = aliases.get(compact)
    if currency:
        warning = f"Currency normalized from '{value}' to {currency}" if raw != currency else None
        return currency, warning
    return None, f"Unknown currency: {value}"


def extract_invoice(path: Path):
    text = path.read_text(encoding="utf-8")
    vendor = _field(text, "Vendor")
    date_raw = _field(text, "Date")
    amount_raw = _field(text, "Amount")
    currency_raw = _field(text, "Currency")
    invoice_no = _field(text, "Invoice Number") or _field(text, "Order Number")
    description = _field(text, "Description")

    date, date_warning = _parse_date(date_raw)
    amount, amount_warning = _parse_amount(amount_raw)
    currency, currency_warning = _parse_currency(currency_raw)
    warnings = [w for w in (date_warning, amount_warning, currency_warning) if w]
    if not vendor:
        warnings.append("Missing vendor")
    if not invoice_no:
        warnings.append("Missing invoice/order number")
    if not description:
        warnings.append("Missing description")

    return {
        "source_file": path.name,
        "vendor": vendor,
        "invoice_date": date,
        "amount": amount,
        "currency": currency,
        "invoice_number": invoice_no,
        "description": description,
        "raw_date": date_raw,
        "raw_currency": currency_raw,
        "warnings": warnings,
        "raw_text": text,
    }


def extract_folder(folder: Path):
    return [extract_invoice(p) for p in sorted(folder.glob("*.txt"))]
