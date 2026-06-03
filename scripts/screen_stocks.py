#!/usr/bin/env python3
"""Screen S&P 500 + watchlist for long-term investment candidates."""

import sys
import json
import os
import time
import argparse
import csv
from pathlib import Path

import yfinance as yf
import requests
import pandas as pd
from io import StringIO

SCRIPT_DIR = Path(__file__).parent
DATA_DIR = SCRIPT_DIR.parent / "data"
SP500_CSV = DATA_DIR / "sp500_tickers.csv"
WATCHLIST_TXT = SCRIPT_DIR.parent / "watchlist.txt"


def load_sp500() -> list[str]:
    if SP500_CSV.exists():
        with open(SP500_CSV) as f:
            reader = csv.DictReader(f)
            return [row["ticker"] for row in reader if row.get("ticker")]

    # Download from Wikipedia with browser-like headers
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml",
        }
        r = requests.get(
            "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
            headers=headers,
            timeout=20,
        )
        r.raise_for_status()
        tables = pd.read_html(StringIO(r.text))
        df = tables[0]
        tickers = df["Symbol"].str.replace(".", "-", regex=False).tolist()
        DATA_DIR.mkdir(exist_ok=True)
        with open(SP500_CSV, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["ticker"])
            for t in tickers:
                writer.writerow([t])
        return tickers
    except Exception as e:
        print(f"Warning: could not fetch S&P 500 list: {e}", file=sys.stderr)
        return []


def load_watchlist() -> list[str]:
    if not WATCHLIST_TXT.exists():
        return []
    tickers = []
    for line in WATCHLIST_TXT.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            tickers.append(line.upper())
    return tickers


def score_ticker(info: dict) -> float:
    """Score a stock 0–100 for long-term quality. Higher = more interesting."""
    score = 50.0

    pe = info.get("trailingPE")
    if pe and pe > 0:
        if pe < 15:
            score += 15
        elif pe < 25:
            score += 8
        elif pe > 50:
            score -= 15

    margin = info.get("profitMargins")
    if margin is not None:
        if margin < 0:
            score -= 20
        elif margin > 0.20:
            score += 15
        elif margin > 0.10:
            score += 8

    rev_growth = info.get("revenueGrowth")
    if rev_growth is not None:
        if rev_growth > 0.20:
            score += 12
        elif rev_growth > 0.10:
            score += 7
        elif rev_growth < 0:
            score -= 10

    de = info.get("debtToEquity")
    if de is not None:
        if de < 50:
            score += 10
        elif de > 200:
            score -= 15

    div_yield = info.get("dividendYield") or 0  # already in % (e.g. 2.18 = 2.18%)
    if div_yield > 2.0:
        score += 5
    if div_yield > 4.0:
        score += 5

    forward_pe = info.get("forwardPE")
    if forward_pe and forward_pe > 0 and pe and pe > 0:
        if forward_pe < pe:
            score += 5  # earnings expected to grow

    return round(min(max(score, 0), 100), 1)


def reason(info: dict) -> str:
    parts = []
    pe = info.get("trailingPE")
    margin = info.get("profitMargins")
    rev_growth = info.get("revenueGrowth")
    div_yield = info.get("dividendYield") or 0

    if pe and 0 < pe < 20:
        parts.append(f"low P/E ({pe:.1f})")
    if margin and margin > 0.15:
        parts.append(f"strong margins ({margin*100:.0f}%)")
    if rev_growth and rev_growth > 0.10:
        parts.append(f"growing revenue ({rev_growth*100:.0f}% YoY)")
    if div_yield > 2.5:
        parts.append(f"dividend yield {div_yield:.1f}%")
    if not parts:
        parts.append("meets quality filters")
    return ", ".join(parts)


def screen(tickers: list[str], limit: int) -> list[dict]:
    results = []
    batch_size = 20

    for i in range(0, len(tickers), batch_size):
        batch = tickers[i : i + batch_size]
        for ticker in batch:
            try:
                info = yf.Ticker(ticker).info
                if not info or info.get("quoteType") is None:
                    continue
                # skip if no earnings data
                if info.get("trailingPE") is None and info.get("profitMargins") is None:
                    continue
                s = score_ticker(info)
                results.append({
                    "ticker": ticker,
                    "company_name": info.get("longName") or info.get("shortName") or ticker,
                    "score": s,
                    "reason": reason(info),
                    "pe_ratio": info.get("trailingPE"),
                    "net_margin_pct": round((info.get("profitMargins") or 0) * 100, 1),
                    "revenue_growth_pct": round((info.get("revenueGrowth") or 0) * 100, 1),
                    "dividend_yield_pct": round(info.get("dividendYield") or 0, 1),
                    "sector": info.get("sector"),
                })
            except Exception:
                continue
        time.sleep(0.5)  # rate limit courtesy

    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:limit]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=8, help="Number of top stocks to return")
    args = parser.parse_args()

    sp500 = load_sp500()
    watchlist = load_watchlist()
    all_tickers = list(dict.fromkeys(watchlist + sp500))  # watchlist first, deduplicated

    print(f"Screening {len(all_tickers)} tickers (watchlist: {len(watchlist)}, S&P500: {len(sp500)})...", file=sys.stderr)

    top = screen(all_tickers, args.limit)
    print(json.dumps(top, indent=2))
