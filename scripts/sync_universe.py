#!/usr/bin/env python3
"""
Sync companies_qualitative.csv to match the active universe (companies_insight.csv).

Run after make quarterly when companies_insight.csv changes:
    python scripts/sync_universe.py

Actions:
  - Add skeleton rows for new tickers (in insight but not in qualitative)
  - Remove stale rows (in qualitative but not in insight)
  - Report what changed
"""

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INSIGHT_CSV    = ROOT / 'data' / 'companies_insight.csv'
QUAL_CSV       = ROOT / 'data' / 'companies_qualitative.csv'
FUNDAMENTAL_CSV = ROOT / 'data' / 'companies_fundamental.csv'


def main():
    insight_tickers = [r['Company'] for r in csv.DictReader(open(INSIGHT_CSV))]
    insight_set     = set(insight_tickers)

    fund = {r['Company']: r for r in csv.DictReader(open(FUNDAMENTAL_CSV))}

    with open(QUAL_CSV) as f:
        reader      = csv.DictReader(f)
        fieldnames  = list(reader.fieldnames)
        qual_rows   = {r['Ticker']: r for r in reader}

    qual_set = set(qual_rows.keys())

    added   = sorted(insight_set - qual_set)
    removed = sorted(qual_set - insight_set)

    if not added and not removed:
        print('Universe in sync — no changes needed.')
        return

    # Remove stale tickers
    for t in removed:
        del qual_rows[t]

    # Add new tickers with skeleton row
    for t in added:
        f_row   = fund.get(t, {})
        sector  = f_row.get('Sector_Simplize') or f_row.get('Sector_VCI') or ''
        new_row = {fn: '' for fn in fieldnames}
        new_row['Ticker'] = t
        new_row['Sector'] = sector
        qual_rows[t] = new_row

    # Preserve original order, append new at end
    ordered = [qual_rows[t] for t in list(qual_rows.keys())]

    with open(QUAL_CSV, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(ordered)

    if removed:
        print(f'Removed {len(removed)} stale tickers: {removed}')
    if added:
        print(f'Added {len(added)} new tickers (empty qualitative): {added}')
        print(f'→ Run /ai-qualitative to fill in Outlook/Drivers/Risks for new tickers.')
    print(f'companies_qualitative.csv: now {len(ordered)} tickers (was {len(qual_set)})')


if __name__ == '__main__':
    main()
