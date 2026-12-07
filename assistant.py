"""Ollama question interpretation and answer wording; calculations remain deterministic."""
import json
import os
import re
import urllib.request
import urllib.error
from datetime import datetime

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")


def _ollama_json(question):
    prompt = f'''Interpret the user's spend-assistant question. Return ONLY valid JSON with keys:
intent (one of spend_vendor_year, duplicates, total_by_currency, count, search, list_all),
vendor (string or null), year (integer or null), term (string or null).
Do not calculate anything. If the user asks which invoices look duplicated, use duplicates.
If they ask total spend with a named vendor in a year, use spend_vendor_year.
If they ask to find/search a vendor, invoice number or description, use search.
If they ask total spend by currency, use total_by_currency. If they ask how many records, use count.
Question: {question}'''
    payload = json.dumps({"model": OLLAMA_MODEL, "stream": False,
                          "format": "json", "messages": [{"role": "user", "content": prompt}],
                          "options": {"temperature": 0}}).encode()
    req = urllib.request.Request(f"{OLLAMA_URL}/api/chat", data=payload,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as response:
        data = json.loads(response.read().decode())
    return json.loads(data["message"]["content"])


def interpret_question(question):
    """Try Llama first; use transparent rules if Ollama is unavailable or returns invalid data."""
    try:
        plan = _ollama_json(question)
        if plan.get("intent") in {"spend_vendor_year", "duplicates", "total_by_currency", "count", "search", "list_all"}:
            return plan, "Ollama"
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError, json.JSONDecodeError):
        pass

    q = question.lower()
    year_match = re.search(r"\b(20\d{2})\b", q)
    year = int(year_match.group(1)) if year_match else datetime.now().year
    vendors = ["northstar office supplies", "brightline software", "greenleaf catering", "apex facilities", "orbit travel", "bluepeak consulting", "harbour printworks"]
    vendor = next((v for v in vendors if v in q), None)
    if "duplicate" in q:
        return {"intent": "duplicates", "vendor": None, "year": None, "term": None}, "Rule-based fallback"
    if "how much" in q or ("spend" in q and vendor):
        return {"intent": "spend_vendor_year", "vendor": vendor, "year": year, "term": None}, "Rule-based fallback"
    if "currency" in q or "by currency" in q:
        return {"intent": "total_by_currency", "vendor": None, "year": None, "term": None}, "Rule-based fallback"
    if "how many" in q or "count" in q:
        return {"intent": "count", "vendor": None, "year": None, "term": None}, "Rule-based fallback"
    if any(w in q for w in ("find", "search", "show me", "which invoice")):
        term = vendor or question.split()[-1]
        return {"intent": "search", "vendor": None, "year": None, "term": term}, "Rule-based fallback"
    return {"intent": "list_all", "vendor": None, "year": None, "term": None}, "Rule-based fallback"


def explain_with_llama(question, result_summary, evidence_summary):
    prompt = f'''You are a careful finance assistant. Explain the computed result in 2-4 concise sentences.
Never change numbers, currencies, dates or claim evidence that is not supplied. If the evidence is incomplete, say so.
User question: {question}
Computed result: {result_summary}
Evidence: {evidence_summary}'''
    payload = json.dumps({"model": OLLAMA_MODEL, "stream": False,
                          "messages": [{"role": "user", "content": prompt}],
                          "options": {"temperature": 0.2}}).encode()
    req = urllib.request.Request(f"{OLLAMA_URL}/api/chat", data=payload,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as response:
        data = json.loads(response.read().decode())
    return data["message"]["content"].strip()
