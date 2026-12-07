from pathlib import Path
from decimal import Decimal
import streamlit as st
import pandas as pd

from extractor import extract_folder
from database import initialize, save_records, all_records, spend_for_vendor, search_records, get_duplicates
from assistant import interpret_question, explain_with_llama, OLLAMA_MODEL

BASE_DIR = Path(__file__).parent
INVOICE_DIR = BASE_DIR / "data" / "invoices"

st.set_page_config(page_title="Local Spend Assistant", page_icon="🧾", layout="wide")
initialize()

st.title("Local Spend Assistant")
st.caption("Fictional invoice extraction, SQLite retrieval and evidence-based Q&A using local Ollama/Llama.")

with st.sidebar:
    st.subheader("Document ingestion")
    st.write(f"Source folder: `{INVOICE_DIR.relative_to(BASE_DIR)}`")
    if st.button("Extract / refresh invoices", type="primary", use_container_width=True):
        records = extract_folder(INVOICE_DIR)
        save_records(records)
        st.success(f"Processed {len(records)} invoice files.")
        st.rerun()
    st.divider()
    st.write("**LLM configuration**")
    st.code(f"Model: {OLLAMA_MODEL}\nURL: http://localhost:11434")
    st.caption("Set OLLAMA_MODEL to use a different installed Llama tag.")

records = all_records()
if not records:
    st.warning("No records in SQLite yet. Select 'Extract / refresh invoices' in the sidebar.")
    st.stop()

c1, c2, c3 = st.columns(3)
c1.metric("Invoice records", len(records))
c2.metric("Records with warnings", sum(bool(r["warnings"]) for r in records))
c3.metric("Currencies", len({r["currency"] for r in records if r["currency"]}))

tab_ask, tab_records, tab_quality = st.tabs(["Ask the assistant", "Structured records", "Data quality"])

with tab_ask:
    st.subheader("Ask a question")
    examples = [
        "How much did we spend with Northstar Office Supplies in 2025?",
        "Which invoices look like duplicates?",
        "What is the total spend by currency?",
        "How many invoices do we have?",
        "Find invoices from Brightline Software",
    ]
    selected = st.selectbox("Example questions", ["Choose a question..."] + examples)
    question = st.text_input("Your question", value="" if selected == "Choose a question..." else selected,
                             placeholder="e.g. How much did we spend with Northstar Office Supplies in 2025?")
    if st.button("Ask", disabled=not question.strip()):
        plan, method = interpret_question(question)
        intent = plan.get("intent")
        evidence = []
        summary = ""
        answer = ""

        if intent == "spend_vendor_year":
            vendor, year = plan.get("vendor"), plan.get("year")
            if not vendor or not year:
                answer = "I couldn't confidently identify both a vendor and year. Try naming them explicitly."
            else:
                evidence = spend_for_vendor(vendor, year)
                totals = {}
                for r in evidence:
                    if r.get("amount") and r.get("currency"):
                        totals[r["currency"]] = totals.get(r["currency"], Decimal("0")) + Decimal(r["amount"])
                summary = "; ".join(f"{cur} {amt:.2f}" for cur, amt in totals.items()) or "No matching records with usable amounts."
                answer = f"Recorded spend with {vendor} in {year}: {summary}." if evidence else f"No invoices were found for {vendor} in {year}."
        elif intent == "duplicates":
            pairs = get_duplicates()
            for a, b, reason in pairs:
                evidence.extend([a, b])
            summary = f"Found {len(pairs)} potential duplicate pair(s)."
            answer = summary if pairs else "No likely duplicates were identified using the current matching rules."
        elif intent == "total_by_currency":
            totals = {}
            for r in records:
                if r.get("amount") and r.get("currency"):
                    totals[r["currency"]] = totals.get(r["currency"], Decimal("0")) + Decimal(r["amount"])
            summary = "; ".join(f"{cur} {amt:.2f}" for cur, amt in sorted(totals.items()))
            evidence = [r for r in records if r.get("amount") and r.get("currency")]
            answer = f"Total recorded spend, grouped by currency: {summary}. Currencies are not combined because no exchange rates are applied."
        elif intent == "count":
            evidence = records
            summary = f"{len(records)} invoice records are stored."
            answer = summary
        elif intent == "search":
            term = plan.get("term") or plan.get("vendor") or ""
            evidence = search_records(term)
            summary = f"Found {len(evidence)} matching record(s) for '{term}'."
            answer = summary
        else:
            evidence = records
            summary = f"There are {len(records)} records across the local invoice dataset."
            answer = summary

        # Llama is used for language only. The deterministic result above remains authoritative.
        try:
            if summary and evidence:
                short_evidence = "; ".join(f"{r.get('source_file')}: {r.get('vendor')}, {r.get('invoice_date')}, {r.get('currency')} {r.get('amount')}" for r in evidence[:12])
                answer = explain_with_llama(question, summary, short_evidence)
                st.caption("Answer wording: Ollama Llama · Numbers and matching records: deterministic Python/SQL")
            else:
                st.caption("Answer generated by deterministic fallback; no LLM wording required.")
        except Exception as exc:
            st.caption(f"Ollama explanation unavailable ({type(exc).__name__}); showing deterministic answer.")

        st.markdown("#### Answer")
        st.write(answer)
        st.caption(f"Question interpretation: {method} · Intent: `{intent}`")
        st.markdown("#### Evidence")
        if evidence:
            display = [{k: r.get(k) for k in ["source_file", "vendor", "invoice_date", "amount", "currency", "invoice_number", "description", "warnings"]} for r in evidence]
            st.dataframe(pd.DataFrame(display), use_container_width=True, hide_index=True)
            with st.expander("View original source text"):
                for r in evidence[:20]:
                    st.markdown(f"**{r.get('source_file')}**")
                    st.code(r.get("raw_text", ""), language="text")
        else:
            st.info("No supporting rows were found.")

with tab_records:
    st.subheader("Extracted structured records")
    view = [{k: r.get(k) for k in ["source_file", "vendor", "invoice_date", "amount", "currency", "invoice_number", "description"]} for r in records]
    st.dataframe(pd.DataFrame(view), use_container_width=True, hide_index=True)

with tab_quality:
    st.subheader("Data quality and extraction warnings")
    warned = [r for r in records if r.get("warnings")]
    if warned:
        st.dataframe(pd.DataFrame([{"File": r["source_file"], "Warnings": r["warnings"], "Raw date": r["raw_date"], "Normalized date": r["invoice_date"], "Raw currency": r["raw_currency"], "Normalized currency": r["currency"]} for r in warned]), use_container_width=True, hide_index=True)
    else:
        st.success("No extraction warnings.")
    st.markdown("**Policy:** missing or unrecognized values remain NULL; normalization is recorded in warnings. No exchange-rate conversion is performed.")
