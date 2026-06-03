#!/usr/bin/env python3
"""Fetch recent news articles for a stock ticker via NewsAPI."""

import sys
import json
import os
from datetime import datetime, timedelta
import requests
from dotenv import load_dotenv

load_dotenv()

NEWSAPI_BASE = "https://newsapi.org/v2/everything"


def fetch(ticker: str, days: int = 30, limit: int = 10) -> dict:
    api_key = os.getenv("NEWSAPI_KEY")
    if not api_key:
        raise ValueError("NEWSAPI_KEY not set. Add it to your .env file.")

    # Use ticker + common company name forms for better results
    from_date = (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")

    params = {
        "q": f'"{ticker}" stock',
        "from": from_date,
        "sortBy": "relevancy",
        "language": "en",
        "pageSize": limit,
        "apiKey": api_key,
    }

    r = requests.get(NEWSAPI_BASE, params=params, timeout=15)
    r.raise_for_status()
    data = r.json()

    if data.get("status") != "ok":
        raise ValueError(f"NewsAPI error: {data.get('message', 'unknown error')}")

    articles = [
        {
            "title": a.get("title", ""),
            "source": a.get("source", {}).get("name", ""),
            "date": a.get("publishedAt", "")[:10],
            "description": a.get("description", "") or "",
            "url": a.get("url", ""),
        }
        for a in data.get("articles", [])
        if a.get("title") and "[Removed]" not in a.get("title", "")
    ]

    return {
        "ticker": ticker.upper(),
        "query_from": from_date,
        "total_results": data.get("totalResults", 0),
        "articles": articles,
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Usage: fetch_news.py <TICKER>"}))
        sys.exit(1)

    ticker = sys.argv[1].upper().strip()
    try:
        result = fetch(ticker)
        print(json.dumps(result, indent=2))
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        sys.exit(1)
