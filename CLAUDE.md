# Stock Research & Decision-Support Tool

A Claude Code project that analyzes stocks and surfaces investment opportunities for long-term investors.

## Setup

1. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

2. Create a `.env` file with your NewsAPI key (get one free at https://newsapi.org):
   ```
   NEWSAPI_KEY=your_key_here
   ```

3. Add stocks to `watchlist.txt` (one ticker per line) to include them in discovery scans.

## Skills

- `/analyze-stock <TICKER>` — Full research pipeline on a single stock → structured Buy/Hold/Sell report
- `/discover-stocks` — Screen S&P 500 + your watchlist and surface the most interesting leads

## Scripts

All scripts output JSON to stdout and exit non-zero on failure.

| Script | Usage |
|--------|-------|
| `scripts/fetch_financials.py` | `python scripts/fetch_financials.py AAPL` |
| `scripts/fetch_sec.py` | `python scripts/fetch_sec.py AAPL` |
| `scripts/fetch_news.py` | `python scripts/fetch_news.py AAPL` |
| `scripts/screen_stocks.py` | `python scripts/screen_stocks.py --limit 8` |

## Reports

Generated reports are saved to `reports/<TICKER>_<DATE>.md`.
