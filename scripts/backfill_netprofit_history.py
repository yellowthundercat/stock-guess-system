#!/usr/bin/env python3
"""
One-time backfill: crawl CafeF's chart-data endpoint (public, no login) for
net-profit-after-tax history (annual + quarterly) across the full company
universe, and save it to data/netprofit_history_annual.csv and
data/netprofit_history_quarterly.csv.

This is a ONE-TIME historical enrichment, run manually when needed (e.g. to
extend coverage to a newly-added ticker, or to backfill years CafeF adds
later). Ongoing updates after this do NOT call CafeF again — see
attribute_finder.resources.get_netprofit_series_kbs(), which appends new
periods from KBS (already used elsewhere in the fetch pipeline) into these
same CSVs on every `update_fundamentals.py` run.

Usage (from project root):
    python scripts/backfill_netprofit_history.py
    python scripts/backfill_netprofit_history.py --tickers HPG,CTD,SSI  # subset
"""

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / 'data'
ANNUAL_CSV = DATA_DIR / 'netprofit_history_annual.csv'
QUARTERLY_CSV = DATA_DIR / 'netprofit_history_quarterly.csv'
COMPANY_FILE = ROOT / 'simple' / 'companies.json'

CAFEF_BASE = 'https://cafef.vn/du-lieu/Ajax/PageNew/GetDataChart.ashx'
HEADERS = {'User-Agent': 'Mozilla/5.0'}
REQUEST_DELAY_SECONDS = 0.4
MAX_RETRIES = 3

# Net-profit-after-tax-for-shareholders indicator code in CafeF's KQKD chart data
INDICATOR = 'LNSTTNDN'


def load_universe() -> list[str]:
    with open(COMPANY_FILE) as f:
        data = json.load(f)
    all_company = data.get('all_company', [])
    invested = set(data.get('invested_company', {}))
    extended = set(data.get('extended_company', []))
    return sorted(set(all_company) | invested | extended)


def _fetch(symbol: str, report_type: str, total_row: int) -> list[dict]:
    """Fetch one (symbol, report_type) series. report_type: 'NAM' or 'QUY'."""
    params = {
        'Type': 1,
        'Symbol': symbol.lower(),
        'TotalRow': total_row,
        'EndDate': '',
        'TypeIndicator': INDICATOR,
        'ReportType': report_type,
        'Sort': 'DESC',
    }
    for attempt in range(MAX_RETRIES):
        try:
            resp = requests.get(CAFEF_BASE, params=params, headers=HEADERS, timeout=10)
            resp.raise_for_status()
            payload = resp.json()
            if not payload.get('Success'):
                return []
            return payload.get('Data') or []
        except Exception as e:
            if attempt == MAX_RETRIES - 1:
                print(f'  ⚠ {symbol} ({report_type}): {e}')
                return []
            time.sleep(2 * (attempt + 1))
    return []


def load_existing_tickers(path: Path, ticker_col: str = 'Ticker') -> set[str]:
    if not path.exists():
        return set()
    with open(path) as f:
        return {row[ticker_col] for row in csv.DictReader(f)}


def backfill(tickers: list[str]):
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    done_annual = load_existing_tickers(ANNUAL_CSV)
    done_quarterly = load_existing_tickers(QUARTERLY_CSV)
    already_done = done_annual & done_quarterly  # only skip if BOTH already crawled

    todo = [t for t in tickers if t not in already_done]
    print(f'{len(tickers)} tickers total, {len(already_done)} already backfilled, {len(todo)} to crawl')

    annual_rows = []
    quarterly_rows = []

    for i, ticker in enumerate(todo, 1):
        annual_data = _fetch(ticker, 'NAM', total_row=40)   # up to 40 years
        for rec in annual_data:
            annual_rows.append({
                'Ticker': ticker,
                'Year': rec['Year'],
                'NetProfit_ThousandVND': rec['Value'],
                'Source': 'cafef',
            })
        time.sleep(REQUEST_DELAY_SECONDS)

        quarterly_data = _fetch(ticker, 'QUY', total_row=80)  # up to 20 years of quarters
        for rec in quarterly_data:
            quarterly_rows.append({
                'Ticker': ticker,
                'Year': rec['Year'],
                'Quarter': rec['Quater'],
                'NetProfit_ThousandVND': rec['Value'],
                'Source': 'cafef',
            })
        time.sleep(REQUEST_DELAY_SECONDS)

        if i % 20 == 0 or i == len(todo):
            print(f'  {i}/{len(todo)} done ({ticker}: {len(annual_data)} years, {len(quarterly_data)} quarters)')

    _append_csv(ANNUAL_CSV, ['Ticker', 'Year', 'NetProfit_ThousandVND', 'Source'], annual_rows)
    _append_csv(QUARTERLY_CSV, ['Ticker', 'Year', 'Quarter', 'NetProfit_ThousandVND', 'Source'], quarterly_rows)

    print(f'✅ Wrote {len(annual_rows)} annual rows, {len(quarterly_rows)} quarterly rows')


def _append_csv(path: Path, fieldnames: list[str], rows: list[dict]):
    if not rows:
        return
    write_header = not path.exists()
    with open(path, 'a', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        if write_header:
            w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tickers', help='Comma-separated subset (default: full universe from companies.json)')
    args = ap.parse_args()

    tickers = [t.strip().upper() for t in args.tickers.split(',')] if args.tickers else load_universe()
    backfill(tickers)


if __name__ == '__main__':
    main()
