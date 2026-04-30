"""
Phase 5: Weekly snapshot of stock_analysis_output_vn.csv.

Saves a copy under data/snapshots/YYYY-WW.csv every time it's run.
Used by generate_report_vn.py to compute week-over-week revisions
(score, outlook, tier transitions).
"""

import os
import shutil
import sys
from datetime import date

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'stock_analysis_output_vn.csv'))
SNAPSHOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data', 'snapshots'))


def main():
    if not os.path.exists(OUT):
        print(f'⚠ {OUT} not found — run generate_report_vn.py first.')
        sys.exit(1)

    os.makedirs(SNAPSHOT_DIR, exist_ok=True)
    today = date.today()
    iso_year, iso_week, _ = today.isocalendar()
    snap_name = f'{iso_year}-W{iso_week:02d}.csv'
    target = os.path.join(SNAPSHOT_DIR, snap_name)

    shutil.copy2(OUT, target)
    print(f'📸 Snapshot saved: {target}')

    # Prune snapshots older than 52 weeks
    snapshots = sorted(f for f in os.listdir(SNAPSHOT_DIR) if f.endswith('.csv'))
    if len(snapshots) > 52:
        for old in snapshots[:-52]:
            os.remove(os.path.join(SNAPSHOT_DIR, old))
            print(f'  🗑 Removed old snapshot {old}')


if __name__ == '__main__':
    main()
