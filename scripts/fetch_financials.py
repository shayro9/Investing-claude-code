#!/usr/bin/env python3
"""Fetch key financial metrics for a stock ticker via yfinance."""

import sys
import json
import yfinance as yf


def fetch(ticker: str) -> dict:
    t = yf.Ticker(ticker)
    info = t.info

    if not info or info.get("quoteType") is None:
        raise ValueError(f"Unknown ticker: {ticker}")

    def safe(key, default=None):
        val = info.get(key, default)
        return val if val not in (None, "N/A", float("inf"), float("-inf")) else default

    # Revenue for last 3 years
    try:
        financials = t.financials
        if financials is not None and not financials.empty:
            rev_row = financials.loc["Total Revenue"] if "Total Revenue" in financials.index else None
            revenue_history = (
                {str(col.date()): int(val) for col, val in rev_row.items() if not isinstance(val, float) or not (val != val)}
                if rev_row is not None else {}
            )
        else:
            revenue_history = {}
    except Exception:
        revenue_history = {}

    # EPS growth YoY
    try:
        earnings = t.earnings_history
        eps_growth_yoy = None
        if earnings is not None and len(earnings) >= 2:
            recent = earnings.iloc[-1]["epsActual"]
            prior = earnings.iloc[-5]["epsActual"] if len(earnings) >= 5 else earnings.iloc[0]["epsActual"]
            if prior and prior != 0:
                eps_growth_yoy = round((recent - prior) / abs(prior) * 100, 2)
    except Exception:
        eps_growth_yoy = None

    return {
        "ticker": ticker.upper(),
        "company_name": safe("longName") or safe("shortName") or ticker.upper(),
        "price": safe("currentPrice") or safe("regularMarketPrice"),
        "52_week_high": safe("fiftyTwoWeekHigh"),
        "52_week_low": safe("fiftyTwoWeekLow"),
        "market_cap": safe("marketCap"),
        "pe_ratio": safe("trailingPE"),
        "forward_pe": safe("forwardPE"),
        "peg_ratio": safe("pegRatio"),
        "revenue_history": revenue_history,
        "net_margin_pct": round(safe("profitMargins", 0) * 100, 2) if safe("profitMargins") is not None else None,
        "debt_to_equity": safe("debtToEquity"),
        "eps_growth_yoy_pct": eps_growth_yoy,
        "dividend_yield_pct": round(safe("dividendYield", 0), 2) if safe("dividendYield") else 0.0,
        "sector": safe("sector"),
        "industry": safe("industry"),
        "summary": safe("longBusinessSummary", "")[:500],
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Usage: fetch_financials.py <TICKER>"}))
        sys.exit(1)

    ticker = sys.argv[1].upper().strip()
    try:
        result = fetch(ticker)
        print(json.dumps(result, indent=2))
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
