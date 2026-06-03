#!/usr/bin/env python3
"""Fetch the most recent 10-Q or 10-K filing text from SEC EDGAR."""

import sys
import json
import re
import time
import requests

HEADERS = {"User-Agent": "investing-research-tool contact@example.com"}
EDGAR_BASE = "https://data.sec.gov"
EDGAR_ARCHIVES = "https://www.sec.gov/Archives/edgar/data"


def get_cik(ticker: str) -> str:
    r = requests.get("https://www.sec.gov/files/company_tickers.json", headers=HEADERS, timeout=15)
    r.raise_for_status()
    data = r.json()
    for entry in data.values():
        if entry.get("ticker", "").upper() == ticker.upper():
            return str(entry["cik_str"]).zfill(10)
    raise ValueError(f"Could not resolve CIK for ticker: {ticker}")


def get_recent_filing(cik: str, form_type: str) -> dict | None:
    url = f"{EDGAR_BASE}/submissions/CIK{cik}.json"
    r = requests.get(url, headers=HEADERS, timeout=15)
    r.raise_for_status()
    data = r.json()

    filings = data.get("filings", {}).get("recent", {})
    forms = filings.get("form", [])
    dates = filings.get("filingDate", [])
    accessions = filings.get("accessionNumber", [])
    primary_docs = filings.get("primaryDocument", [])

    for i, (form, date, acc) in enumerate(zip(forms, dates, accessions)):
        if form == form_type:
            primary = primary_docs[i] if i < len(primary_docs) else None
            return {"date": date, "accession": acc, "primary_doc": primary}
    return None


def get_primary_doc(cik: str, accession: str, primary_doc: str | None) -> str:
    """Return the URL of the primary document in a filing."""
    cik_int = int(cik)
    acc_nodash = accession.replace("-", "")

    if primary_doc:
        return f"{EDGAR_ARCHIVES}/{cik_int}/{acc_nodash}/{primary_doc}"

    # Fallback: parse index page for the main .htm document
    index_url = f"{EDGAR_ARCHIVES}/{cik_int}/{acc_nodash}/{accession}-index.htm"
    r = requests.get(index_url, headers=HEADERS, timeout=15)
    r.raise_for_status()

    links = re.findall(r'href="(/Archives/edgar/data/[^"]+\.htm)"', r.text, re.IGNORECASE)
    for link in links:
        name = link.split("/")[-1].lower()
        if "ex" not in name and "index" not in name:
            return f"https://www.sec.gov{link}"

    raise ValueError("No primary document found in filing index")


def get_filing_text(doc_url: str) -> str:
    r = requests.get(doc_url, headers=HEADERS, timeout=30)
    r.raise_for_status()

    # Strip HTML tags and clean up
    text = re.sub(r"<[^>]+>", " ", r.text)
    text = re.sub(r"&#\d+;|&[a-zA-Z]+;", " ", text)
    text = re.sub(r"\s{3,}", "\n\n", text)
    text = re.sub(r"[^\x20-\x7E\n]", " ", text)

    # Locate the real MD&A section — find the last substantive occurrence of the header
    # (skip TOC entries which are followed only by page numbers)
    header_pattern = re.compile(
        r"item\s+2[\.\s]+management.{0,80}discussion.{0,60}analysis",
        re.IGNORECASE,
    )
    last_pos = None
    for m in header_pattern.finditer(text):
        # check there's substantial content nearby (not just a page number)
        following = text[m.end() : m.end() + 200].strip()
        if len(re.sub(r"\s+", "", following)) > 50:
            last_pos = m.end()

    if last_pos is not None:
        section = text[last_pos : last_pos + 6000].strip()
        # Skip the forward-looking disclaimer to reach the actual business overview
        # Look for "OVERVIEW" or "Highlights" as a standalone heading (often ALL CAPS or followed by newline)
        highlight_match = re.search(
            r"\n(OVERVIEW|HIGHLIGHTS|EXECUTIVE\s+SUMMARY|RESULTS\s+OF\s+OPERATIONS\n|REVENUE\s*\n)",
            section,
            re.IGNORECASE,
        )
        if highlight_match and highlight_match.start() < 3000:
            section = section[highlight_match.start():].strip()
        return section[:4000]

    # Fallback: window starting ~55% in (past financial statements, into MD&A territory)
    words = text.split()
    start = int(len(words) * 0.55)
    return " ".join(words[start : start + 800])


def fetch(ticker: str) -> dict:
    cik = get_cik(ticker)
    time.sleep(0.2)

    filing = get_recent_filing(cik, "10-Q")
    form_type = "10-Q"
    if not filing:
        filing = get_recent_filing(cik, "10-K")
        form_type = "10-K"
    if not filing:
        raise ValueError(f"No 10-Q or 10-K found for {ticker}")

    time.sleep(0.2)
    doc_url = get_primary_doc(cik, filing["accession"], filing.get("primary_doc"))

    time.sleep(0.2)
    text = get_filing_text(doc_url)

    return {
        "ticker": ticker.upper(),
        "form_type": form_type,
        "filing_date": filing["date"],
        "doc_url": doc_url,
        "mda_excerpt": text,
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Usage: fetch_sec.py <TICKER>"}))
        sys.exit(1)

    ticker = sys.argv[1].upper().strip()
    try:
        result = fetch(ticker)
        print(json.dumps(result, indent=2))
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
