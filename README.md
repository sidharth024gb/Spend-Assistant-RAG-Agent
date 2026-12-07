# Local Spend Assistant

A small local invoice-processing and spend Q&A prototype. It uses fictional text invoices, Python extraction, SQLite, Streamlit and a local Ollama Llama model. No external API key is required.

## Requirements
- Python 3.10+
- Ollama installed and running: https://ollama.com/
- A Llama model pulled locally. The default is `llama3`.

## Run on Windows
Open PowerShell in this project folder:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
ollama pull llama3
ollama serve
```

Open a second PowerShell window in the project folder, activate the environment, then run:

```powershell
streamlit run app.py
```

Open the local URL printed by Streamlit (normally http://localhost:8501). Click **Extract / refresh invoices** in the sidebar, then ask questions.

If you already have another Llama model installed, set its exact Ollama tag before starting Streamlit, for example:

```powershell
$env:OLLAMA_MODEL = "llama3:latest"
streamlit run app.py
```

Ollama's default local API URL is `http://localhost:11434`. Override it with `OLLAMA_URL` if needed.

## Example questions
1. How much did we spend with Northstar Office Supplies in 2025?
2. Which invoices look like duplicates?
3. What is the total spend by currency?
4. How many invoices do we have?
5. Find invoices from Brightline Software.

## Design decisions
- **Extraction:** invoices are deliberately simple text files with labelled fields. Python regex extracts the fields. Dates are normalized to ISO `YYYY-MM-DD`; amount values use decimal strings; known currency variants are normalized.
- **Messy data:** missing or unrecognized values are stored as NULL and surfaced in the Data Quality tab. Currency typo/spacing normalization is explicitly recorded as a warning. Original source text is retained for auditability.
- **Storage:** SQLite keeps the prototype self-contained. Each source filename is unique, so re-ingestion updates rather than duplicates the row.
- **LLM role:** Ollama Llama interprets the question into a small allowlisted intent and can phrase the computed answer. It is not allowed to perform arithmetic. A transparent rule-based fallback keeps the core demo usable if Ollama is unavailable.
- **Retrieval and calculation:** SQL filters/search retrieve rows; Python `Decimal` performs sums. Totals are grouped by currency and never combined across currencies.
- **Duplicate detection:** a conservative heuristic flags pairs with the same vendor, amount and currency, plus either the same invoice number or same description. This is a review flag, not proof of fraud or duplication.
- **Evidence:** every answer displays supporting structured rows and allows inspection of original invoice text.

## What works
- Ten fictional invoice/purchase records are included.
- Extraction of vendor, date, amount, currency, invoice/order number and description.
- SQLite persistence and repeatable ingestion.
- Natural-language question interpretation with Ollama and a local fallback.
- Vendor/year spend, currency totals, count, search and potential duplicate queries.
- Evidence rows, source snippets and visible data-quality warnings.

## Limitations and next improvements
- The input format is labelled text, not scanned PDF/image OCR. Add PDF text extraction and OCR for real document layouts.
- Intent interpretation is intentionally narrow. Add schema validation, more robust entity matching and user clarification for ambiguous questions.
- Duplicate detection is a simple heuristic. Improve it with fuzzy vendor/description matching and date/amount tolerances, then require human review.
- No FX rates are applied; amounts in different currencies must not be summed together.
- Add automated tests, structured ingestion logs, pagination and export controls before production use.
- SQLite is suitable for this local demo; PostgreSQL and authentication would be more appropriate for a multi-user deployment.

## Time and tools used
Target build time: no more than three hours. Record your actual elapsed time before submission rather than claiming an unmeasured duration.

Tools: Python, Streamlit, SQLite and Ollama. ChatGPT was used as a coding assistant to help design and scaffold the prototype. All invoice content is synthetic and was created for this exercise.

## Submission checklist
- [ ] Run locally and verify Ollama model availability.
- [ ] Click Extract / refresh invoices and inspect all 10 rows.
- [ ] Run the five sample questions and capture their answers/evidence.
- [ ] Record actual time spent and any issues encountered.
- [ ] Remove the generated `spend_assistant.db` if you want a clean first-run repository; it is recreated automatically.
