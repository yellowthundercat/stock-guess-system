#!/usr/bin/env python3
"""
Backfill missing columns in older snapshots.

Usage (from project root):
    python scripts/backfill_snapshot.py --week 2026-W18

Two operations:
  1. Copy static cols (O 1Y Score, Free Float %, Gross Margin, Net Margin)
     from the newest snapshot — these change slowly week-to-week.
  2. Compute Return 1W/1M/3M/6M from historical price data as of the
     snapshot's reference date (Friday of that ISO week).
"""

import argparse
import csv
import datetime
import sys
import time
from pathlib import Path

# ── project root on sys.path so attribute_finder is importable ───────────────
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from attribute_finder.resources import manual_load_quote, _apply_proxy_for_vnstock
from attribute_finder.constant import CLOSE
from dateutil.relativedelta import relativedelta
import pandas as pd

SNAPSHOTS_DIR = ROOT / 'data' / 'snapshots'

STATIC_COLS  = ['O 1Y Score', 'Free Float %', 'Gross Margin', 'Net Margin']
RETURN_COLS  = ['Return 1W', 'Return 1M', 'Return 3M', 'Return 6M']
ALL_NEW_COLS = STATIC_COLS + RETURN_COLS


def week_to_friday(iso_week: str) -> datetime.date:
    """'2026-W18' → Friday of that week (reference price date)."""
    year, w = iso_week.split('-W')
    # ISO week: Monday=1 … Friday=5
    monday = datetime.date.fromisocalendar(int(year), int(w), 1)
    return monday + datetime.timedelta(days=4)


def load_snapshot(path: Path) -> tuple[list[str], list[dict]]:
    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames)
        rows = list(reader)
    return fieldnames, rows


def save_snapshot(path: Path, fieldnames: list[str], rows: list[dict]):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)


def newest_snapshot_excluding(exclude: str) -> Path | None:
    snaps = sorted(SNAPSHOTS_DIR.glob('*.csv'))
    snaps = [s for s in snaps if s.stem != exclude]
    return snaps[-1] if snaps else None


def copy_static_cols(target_rows: list[dict], source_path: Path) -> int:
    """Copy STATIC_COLS from source snapshot into target rows. Returns updated count."""
    _, src_rows = load_snapshot(source_path)
    src = {r['Ticker']: r for r in src_rows}
    updated = 0
    for row in target_rows:
        ticker = row['Ticker']
        if ticker not in src:
            continue
        for col in STATIC_COLS:
            if not row.get(col) and src[ticker].get(col):
                row[col] = src[ticker][col]
                updated += 1
    return updated


def compute_returns(ticker: str, as_of: datetime.date) -> dict:
    """Fetch price history and compute 1W/1M/3M/6M returns as of `as_of`."""
    _apply_proxy_for_vnstock()
    start = datetime.datetime.combine(as_of - relativedelta(months=7), datetime.time())
    end   = datetime.datetime.combine(as_of, datetime.time())

    try:
        df = manual_load_quote(ticker, start, end, '1D')
    except Exception as e:
        print(f'  [{ticker}] price fetch error: {e}')
        return {}

    if df is None or df.empty or len(df) < 5:
        print(f'  [{ticker}] insufficient price data')
        return {}

    # Use last available trading day on or before as_of
    ref_price = df[CLOSE].iloc[-1]
    ref_date  = pd.Timestamp(as_of)

    def ret(months=None, days=None):
        if months is not None:
            target = ref_date - relativedelta(months=months)
        else:
            target = ref_date - pd.Timedelta(days=days)
        idx = df.index.get_indexer([target], method='nearest')[0]
        old = df[CLOSE].iloc[idx]
        return round((ref_price - old) / old, 4) if old else 0.0

    return {
        'Return 1W': ret(days=7),
        'Return 1M': ret(months=1),
        'Return 3M': ret(months=3),
        'Return 6M': ret(months=6),
    }


def ensure_cols(fieldnames: list[str]) -> list[str]:
    for col in ALL_NEW_COLS:
        if col not in fieldnames:
            fieldnames.append(col)
    return fieldnames


def main():
    parser = argparse.ArgumentParser(description='Backfill snapshot columns')
    parser.add_argument('--week', required=True,
                        help='ISO week to backfill, e.g. 2026-W18')
    parser.add_argument('--skip-returns', action='store_true',
                        help='Only copy static cols, skip price fetch')
    parser.add_argument('--skip-static', action='store_true',
                        help='Only compute returns, skip static copy')
    parser.add_argument('--delay', type=float, default=0.3,
                        help='Seconds between price API calls (default 0.3)')
    args = parser.parse_args()

    target_path = SNAPSHOTS_DIR / f'{args.week}.csv'
    if not target_path.exists():
        sys.exit(f'Snapshot not found: {target_path}')

    fieldnames, rows = load_snapshot(target_path)
    fieldnames = ensure_cols(fieldnames)
    print(f'Loaded {target_path.name}: {len(rows)} tickers, {len(fieldnames)} cols')

    # ── Step 1: copy static cols ──────────────────────────────────────────────
    if not args.skip_static:
        src = newest_snapshot_excluding(args.week)
        if src is None:
            print('No other snapshot found for static copy — skipping')
        else:
            print(f'\nStep 1: copying static cols from {src.name}')
            n = copy_static_cols(rows, src)
            print(f'  Updated {n} cell(s)')

    # ── Step 2: compute returns from price history ────────────────────────────
    if not args.skip_returns:
        as_of = week_to_friday(args.week)
        print(f'\nStep 2: computing returns as of {as_of} ({len(rows)} tickers)')

        rows_by_ticker = {r['Ticker']: r for r in rows}
        missing = [r for r in rows if not r.get('Return 1M')]
        already = len(rows) - len(missing)
        if already:
            print(f'  {already} tickers already have returns, fetching {len(missing)} remaining')

        for i, row in enumerate(missing, 1):
            ticker = row['Ticker']
            print(f'  [{i}/{len(missing)}] {ticker}', end=' ', flush=True)
            rets = compute_returns(ticker, as_of)
            if rets:
                row.update(rets)
                print(f"R1M={rets['Return 1M']:+.2%} R3M={rets['Return 3M']:+.2%} R6M={rets['Return 6M']:+.2%}")
            else:
                print('SKIP')
            # Save every 10 tickers so crash/interrupt is resumable
            if i % 10 == 0:
                save_snapshot(target_path, fieldnames, rows)
                print(f'  → checkpoint saved ({i}/{len(missing)})')
            elif i < len(missing):
                time.sleep(args.delay)

    # ── Final save ────────────────────────────────────────────────────────────
    save_snapshot(target_path, fieldnames, rows)
    print(f'\nSaved {target_path.name} ({len(fieldnames)} cols)')

    # Verify
    filled = {col: sum(1 for r in rows if r.get(col, '').strip()) for col in ALL_NEW_COLS}
    print('\nCoverage after backfill:')
    for col, n in filled.items():
        print(f'  {col}: {n}/{len(rows)} ({n/len(rows)*100:.0f}%)')


if __name__ == '__main__':
    main()
