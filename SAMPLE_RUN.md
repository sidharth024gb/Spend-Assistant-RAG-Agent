# Sample questions, computed results and evidence

These are deterministic expected results from the included 10-record dataset. Llama may phrase the response differently, but the displayed records and Python-calculated totals should support the same result.

## 1. How much did we spend with Northstar Office Supplies in 2025?

**Computed answer:** GBP 2,500.00.

**Evidence:** `INV-1001.txt` and `INV-1005.txt`, each for GBP 1,250.00, dated 2025-01-15. They share invoice number `INV-1001` and description, so they are also flagged as a likely duplicate pair.

## 2. Which invoices look like duplicates?

**Computed answer:** One potential duplicate pair.

**Evidence:** `INV-1001.txt` and `INV-1005.txt`. The vendor, amount, currency, invoice number and description match. This is a review flag, not a definitive conclusion.

## 3. What is the total spend by currency?

**Computed answer:** GBP 7,191.25; EUR 980.00; USD 5,600.00.

**Evidence:** All records with a successfully parsed amount and currency. Totals are kept separate by currency; no FX conversion is performed.

## 4. How many invoices do we have?

**Computed answer:** 10 records.

**Evidence:** All 10 rows in the SQLite `invoices` table.

## 5. Find invoices from Brightline Software.

**Computed answer:** Two matching records.

**Evidence:** `INV-1002.txt` (GBP 2,400.00, 2025-02-02) and `INV-1009.txt` (USD 2,400.00, 2026-01-12). The second record's source currency text is `US D`; it is normalized to USD and the normalization is shown as a warning.

## Data-quality examples

- `INV-1010.txt` has no invoice/order number. The database stores this as NULL and displays a warning.
- The dataset mixes ISO dates, day/month/year dates, abbreviated month names and full month names. Recognized values are normalized to ISO dates.
- `INV-1009.txt` contains the currency typo/spacing variant `US D`, normalized to USD with a visible warning.
