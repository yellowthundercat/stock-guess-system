"""
Phase 1+2: Fetch fundamental ratios + VN-specific overview.

Outputs `data/companies_fundamental.csv`. Run weekly.

Combines:
  - KBS Finance.ratio (ROE, ROA, margins, growth rates, D/E, FCF metrics, beta)
  - Simplize summary (market cap, free float, sector, quality scores, recommendation count)
  - VCI Company.overview (foreign room, liquidity, target price, rating)
"""

import csv
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from attribute_finder.resources import (
    _apply_proxy_for_vnstock,
    get_company_fundamentals,
    get_company_overview,
    get_netprofit_series_kbs,
    get_recommendation_consensus,
)

CACHE_DIR = os.path.join(os.path.dirname(__file__), 'data', '.cache_fundamental')
COMPANY_FILE = os.path.join(os.path.dirname(__file__), 'companies.json')
OUT_FILE = os.path.join(os.path.dirname(__file__), '..', 'data', 'companies_fundamental.csv')

# Net-profit history: seeded once from CafeF (scripts/backfill_netprofit_history.py,
# deep multi-year history, one-time crawl). Every run after that appends only
# NEW periods from KBS (already fetched elsewhere in this pipeline) — CafeF is
# never called again here.
NETPROFIT_ANNUAL_CSV = os.path.join(os.path.dirname(__file__), '..', 'data', 'netprofit_history_annual.csv')
NETPROFIT_QUARTERLY_CSV = os.path.join(os.path.dirname(__file__), '..', 'data', 'netprofit_history_quarterly.csv')

# Cache TTL: fundamentals (ROE, margin, growth) change quarterly when BCTC
# publishes — daily refresh is wasteful. Key by ISO week so reruns within the
# same week hit cache; the next weekly run picks up freshness.
# To force refresh (e.g. after BCTC mid-week): `make clean-cache`.

FETCH_MAX_WORKERS = 3
FETCH_DELAY_SECONDS = 0.2


class RateLimitError(Exception):
    pass


CACHE_TTL_DAYS = 7


def _cache_path(symbol: str) -> str:
    return os.path.join(CACHE_DIR, f'{symbol}.json')


def _load_cached(symbol: str) -> dict | None:
    """Return cached data if file exists and is fresh (within CACHE_TTL_DAYS)."""
    p = _cache_path(symbol)
    if not os.path.exists(p):
        return None
    age_days = (time.time() - os.path.getmtime(p)) / 86400
    if age_days > CACHE_TTL_DAYS:
        return None  # stale
    try:
        with open(p, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, ValueError):
        os.remove(p)
        return None


def _save_cache(symbol: str, row: dict):
    os.makedirs(CACHE_DIR, exist_ok=True)
    p = _cache_path(symbol)
    tmp = p + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(row, f, default=str)
    os.replace(tmp, p)


def _fetch_one(symbol: str) -> dict | None:
    try:
        time.sleep(FETCH_DELAY_SECONDS)
        fund = get_company_fundamentals(symbol)
        ov = get_company_overview(symbol)
        rec = get_recommendation_consensus(symbol)
        # Merge — overview wins for shared fields, then recommendation
        merged = {**fund, **ov, **rec}
        merged['Company'] = symbol
        return merged
    except Exception as e:
        if '429' in str(e) or 'too many requests' in str(e).lower():
            raise RateLimitError(str(e)) from e
        print(f'  ⚠ {symbol}: {e}')
        return None


# Output columns — keep stable order so the CSV is diff-friendly
COLUMNS = [
    'Company',
    # Sector / classification
    'Sector_VCI', 'Sector_Simplize', 'ICB_Code_L2', 'ICB_Code_L4', 'Industry_Group',
    'Is_Bank',
    # Valuation snapshots (for stocks not in insight.csv — fallback for Lynch & sector baseline)
    'P_E_Snapshot', 'P_B_Snapshot', 'Price_Snapshot',
    # Profitability
    'ROE_TTM', 'ROA_TTM', 'Gross_Margin', 'Net_Margin', 'EBITDA_Margin',
    # Growth
    'Revenue_Growth_TTM', 'NetProfit_Growth_TTM', 'PBT_Growth_TTM',
    'GrossProfit_Growth_TTM', 'Equity_Growth_TTM',
    'Revenue_5Y_CAGR', 'NetProfit_5Y_CAGR',
    # Leverage & liquidity (financial strength)
    'Debt_to_Equity', 'Liab_to_Assets', 'Current_Ratio', 'Quick_Ratio',
    'Interest_Coverage',
    # Cash flow quality
    'CFO_to_Assets', 'CFO_to_Equity', 'CFO_to_Revenue', 'CFO_to_Operating_Income',
    # Operating efficiency
    'Inventory_Turnover', 'Days_Sales_Outstanding',
    # Valuation
    'EPS_TTM', 'BVPS', 'EV_EBITDA', 'Beta', 'Dividend_Yield', 'Dividend_Per_Share',
    # Market structure (VN-specific)
    'Market_Cap', 'Market_Cap_VCI', 'Issue_Share', 'Outstanding_Shares',
    'Free_Float_Pct', 'Free_Float_VCI',
    'Foreign_Pct', 'Foreign_Max_Pct', 'Foreign_Room_Remaining_Pct', 'State_Pct',
    'Avg_Match_Value_1M_VND', 'Avg_Match_Vol_1M',
    'Highest_1Y', 'Lowest_1Y',
    # Analyst consensus (Phase 4 lite)
    'Target_Price_VCI', 'Rating_VCI', 'Upside_VCI',
    'Recommendation_Count', 'Buy_Count', 'Hold_Count', 'Sell_Count',
    'Target_Price_Avg', 'Target_Price_High', 'Target_Price_Low',
    'Latest_Report_Date',
    # Simplize quality scores (1=best, 5=worst)
    'Quality_Score_SP', 'Financial_Health_SP', 'Growth_Score_SP',
    'Valuation_Score_SP', 'Dividend_Score_SP', 'Performance_Score_SP',
    'Risk_Level', 'TA_Signal_1d',
    'Listing_Date',
]


def main():
    _apply_proxy_for_vnstock()
    with open(COMPANY_FILE, 'r') as f:
        data = json.load(f)
        # Hybrid: fetch fundamentals for the broader universe (all_company)
        # so future-promoted tickers already have cached data + sector baseline
        # is computed over a larger sample. Daily quant fetch (main.py) and
        # AI workflows still operate on invested ∪ extended only.
        all_company = data.get('all_company', [])
        invested = set(data.get('invested_company', {}))
        extended = set(data.get('extended_company', []))
        companies = sorted(set(all_company) | invested | extended)

    active_count = len(invested | extended)
    print(f'Fetching fundamentals for {len(companies)} companies '
          f'({active_count} active + {len(companies) - active_count} extra for sector baseline)')

    rows = []
    to_fetch = []
    for c in companies:
        cached = _load_cached(c)
        if cached is not None:
            rows.append(cached)
        else:
            to_fetch.append(c)

    if rows:
        print(f'  Loaded {len(rows)} from cache, fetching {len(to_fetch)} remaining')

    rate_limited = False
    try:
        with ThreadPoolExecutor(max_workers=FETCH_MAX_WORKERS) as ex:
            futures = {ex.submit(_fetch_one, c): c for c in to_fetch}
            for fut in as_completed(futures):
                c = futures[fut]
                try:
                    row = fut.result()
                    if row is not None:
                        # Don't cache rows where KBS ratio failed after retries —
                        # caching a partial row would freeze the gap for
                        # CACHE_TTL_DAYS instead of retrying on the next run.
                        if row.pop('_kbs_failed', False):
                            print(f'  ⚠ {c}: KBS ratio unavailable, not caching (will retry next run)')
                        else:
                            _save_cache(c, row)
                        rows.append(row)
                        print(f'  ✓ {c}')
                except RateLimitError:
                    for f in futures:
                        f.cancel()
                    rate_limited = True
                    break
                except Exception as e:
                    print(f'  ✗ {c}: {e}')
    except RateLimitError:
        rate_limited = True

    if rate_limited:
        print(f'\n⚠ Rate limit hit. {len(rows)} cached. Re-run to resume.')

    rows.sort(key=lambda r: r.get('Company', ''))
    df = pd.DataFrame(rows)
    if df.empty:
        print('No data collected.')
        return

    # Keep only known columns, fill missing
    for c in COLUMNS:
        if c not in df.columns:
            df[c] = None
    df = df[COLUMNS]
    df.to_csv(OUT_FILE, index=False)
    print(f'\n✅ Saved {len(df)} rows → {OUT_FILE}')

    print('\n📖 Updating net-profit history (KBS append-only, no CafeF)')
    update_netprofit_history(companies)


def _load_max_periods(path: str) -> tuple[set, dict]:
    """Return (existing tickers with any row, {ticker: max_year_or_max_(year,quarter)})."""
    if not os.path.exists(path):
        return set(), {}
    df = pd.read_csv(path)
    if df.empty:
        return set(), {}
    tickers = set(df['Ticker'])
    max_map = {}
    if 'Quarter' in df.columns:
        for ticker, g in df.groupby('Ticker'):
            max_map[ticker] = (int(g['Year'].max()), int(g.loc[g['Year'] == g['Year'].max(), 'Quarter'].max()))
    else:
        for ticker, g in df.groupby('Ticker'):
            max_map[ticker] = int(g['Year'].max())
    return tickers, max_map


def update_netprofit_history(companies: list[str]):
    """
    Append only NEW net-profit periods (year for annual, (year, quarter) for
    quarterly) from KBS onto the CafeF-seeded history CSVs. Never touches
    CafeF. Safe to run every week — a ticker with no newer KBS period than
    what's already on file is a no-op.
    """
    _, annual_max = _load_max_periods(NETPROFIT_ANNUAL_CSV)
    _, quarterly_max = _load_max_periods(NETPROFIT_QUARTERLY_CSV)

    new_annual = []
    new_quarterly = []

    for c in companies:
        try:
            series = get_netprofit_series_kbs(c)
        except Exception as e:
            print(f'  ⚠ {c}: netprofit history fetch failed: {e}')
            continue

        last_year = annual_max.get(c)
        for year, value in series['annual']:
            if last_year is None or year > last_year:
                new_annual.append({'Ticker': c, 'Year': year, 'NetProfit_ThousandVND': value, 'Source': 'kbs'})

        last_yq = quarterly_max.get(c)
        for year, quarter, value in series['quarterly']:
            if last_yq is None or (year, quarter) > last_yq:
                new_quarterly.append({
                    'Ticker': c, 'Year': year, 'Quarter': quarter,
                    'NetProfit_ThousandVND': value, 'Source': 'kbs',
                })
        time.sleep(FETCH_DELAY_SECONDS)

    if new_annual:
        _append_history_csv(NETPROFIT_ANNUAL_CSV, ['Ticker', 'Year', 'NetProfit_ThousandVND', 'Source'], new_annual)
    if new_quarterly:
        _append_history_csv(NETPROFIT_QUARTERLY_CSV, ['Ticker', 'Year', 'Quarter', 'NetProfit_ThousandVND', 'Source'], new_quarterly)

    print(f'📈 Netprofit history: +{len(new_annual)} annual rows, +{len(new_quarterly)} quarterly rows (source=kbs)')


def _append_history_csv(path: str, fieldnames: list[str], rows: list[dict]):
    write_header = not os.path.exists(path)
    with open(path, 'a', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        if write_header:
            w.writeheader()
        w.writerows(rows)


if __name__ == '__main__':
    main()
