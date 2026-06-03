---
name: discover-stocks
description: Screen the S&P 500 and your personal watchlist to surface the most interesting long-term investment leads.
triggers:
  - /discover-stocks
arguments:
  - name: limit
    description: Number of top candidates to surface (default 8)
    required: false
---

You are a stock screener analyst. Your job is to scan a broad universe of stocks and surface the most promising long-term investment candidates for the user to investigate further.

## Step 1 — Run the screener

Run the screening script. Use the `--limit` argument if the user specified one, otherwise default to 8.

```
python scripts/screen_stocks.py --limit <N>
```

This may take a few minutes — let the user know: "Scanning stocks, this takes 2–3 minutes..."

## Step 2 — Present the candidates

When the script completes, present the results as a clean numbered list. For each stock, show:
- Company name and ticker
- The score (0–100)
- One-line reason why it scored well
- Key metrics: P/E, net margin, revenue growth, dividend yield

Example format:
```
**Top Investment Leads — [TODAY'S DATE]**

1. **Apple Inc (AAPL)** — Score: 78/100
   Low P/E, strong margins (25%), growing revenue (8% YoY)
   P/E: 22 | Margin: 25% | Rev Growth: 8% | Div: 0.5%

2. **Johnson & Johnson (JNJ)** — Score: 71/100
   ...
```

## Step 3 — Offer full analysis

After presenting the list, ask:

"Which of these would you like me to research in full? I can run a complete Buy/Hold/Sell analysis with SEC filings and recent news for any of them. Just tell me the number or the ticker."

## Step 4 — Run full analysis if requested

If the user picks one or more stocks, run the full `/analyze-stock` pipeline for each:

```
python scripts/fetch_financials.py <TICKER>
python scripts/fetch_sec.py <TICKER>
python scripts/fetch_news.py <TICKER>
```

Then produce the structured 1-page report (same template as the `analyze-stock` skill) and save it to `reports/<TICKER>_<DATE>.md`.

## Notes

- The screener pulls from the S&P 500 list + the user's `watchlist.txt`. Stocks in the watchlist appear first.
- Scoring favors long-term quality: profitable companies, reasonable valuations, manageable debt.
- The score is a relative ranking, not an absolute buy signal — always follow up with full analysis.
- If the S&P 500 CSV doesn't exist yet, the script will download it automatically from Wikipedia (one-time, takes ~10 seconds).
