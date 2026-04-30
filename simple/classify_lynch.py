"""
Peter Lynch's 6-category classification (One Up On Wall Street).

Rule-based classification using fundamentals already fetched:
  - Slow Grower:  EPS growth <8%/yr, dividend-paying, mature
  - Stalwart:     EPS growth 8-15%/yr, large cap, ROE solid
  - Fast Grower:  EPS growth >20%/yr (5Y CAGR or recent TTM)
  - Cyclical:     volatile earnings, in cyclical sector
  - Turnaround:   recovering from losses (TTM growth >100% from low base)
  - Asset Play:   P/B <1, market cap < book value, hidden assets

Reads:  data/companies_fundamental.csv + data/companies_insight.csv
Writes: data/companies_lynch.csv

This is a starting point — for nuanced cases (Asset Play with hidden land,
true Turnaround with new management) you should manually override the
result via an AI agent or domain knowledge later.
"""

import csv
from pathlib import Path

_BASE = Path(__file__).resolve().parent.parent
FUND_FILE = _BASE / 'data' / 'companies_fundamental.csv'
INSIGHT_FILE = _BASE / 'data' / 'companies_insight.csv'
OUT_FILE = _BASE / 'data' / 'companies_lynch.csv'

# Sector → cyclicality. VN market mapping (English VCI sector names + Vietnamese Simplize).
CYCLICAL_SECTORS = {
    'Basic Resources',          # steel, mining (HPG, HSG, NKG)
    'Oil & Gas',                # petroleum (BSR, PVD, GAS)
    'Chemicals',                # phân bón, hóa chất (DPM, DCM)
    'Real Estate',              # bất động sản (DXG, NLG, KDH)
    'Construction & Materials', # xây dựng + vật liệu (CTD, BMP)
    'Automobiles & Parts',
    'Industrial Goods & Services',
    'Nguyên vật liệu',          # Simplize VN
    'Năng lượng',
    'Bất động sản',
}

DEFENSIVE_SECTORS = {
    'Banks', 'Financial Services', 'Insurance',
    'Health Care', 'Food & Beverage', 'Personal & Household Goods',
    'Utilities', 'Telecommunications',
    'Tài chính', 'Hàng tiêu dùng', 'Y tế', 'Tiện ích',
}


def _f(v, default=None):
    if v is None or v == '' or v == 'None':
        return default
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def classify(row: dict) -> tuple[str, str]:
    """
    Returns (category, reason).
    Categories: Fast | Stalwart | Slow | Cyclical | Turnaround | Asset | Unknown
    """
    sector = (row.get('Sector_VCI') or row.get('Sector_Simplize') or '').strip()
    market_cap = _f(row.get('Market_Cap')) or _f(row.get('Market_Cap_VCI')) or 0
    # Fallback chain: insight (P/E, P/B) → fundamental snapshot (P_E_Snapshot)
    pb = _f(row.get('P/B')) or _f(row.get('P_B_Snapshot'))
    # pe kept available via row[] for callers that need it; not used directly here
    roe = _f(row.get('ROE_TTM'))
    div_yield = _f(row.get('Dividend_Yield'))
    growth_5y = _f(row.get('NetProfit_5Y_CAGR'))
    growth_ttm = _f(row.get('NetProfit_Growth_TTM'))
    rev_growth_ttm = _f(row.get('Revenue_Growth_TTM'))

    is_cyclical_sector = sector in CYCLICAL_SECTORS

    # 1. Asset Play: P/B clearly below 1, market cap < book equity
    #    (and not a bank — banks can structurally trade <1 P/B)
    if pb is not None and pb < 0.9 and sector not in {'Banks', 'Tài chính'}:
        return 'Asset', f'P/B {pb:.2f} <1, possible hidden value'

    # 2. Turnaround: huge TTM growth from a depressed base (came back from losses or near-zero)
    #    Signal: TTM growth >100% AND 5Y CAGR negative or very low
    if growth_ttm is not None and growth_ttm > 80:
        if growth_5y is None or growth_5y < 5:
            return 'Turnaround', f'NetProfit TTM +{growth_ttm:.0f}% from low base (5Y {growth_5y})'

    # 3. Cyclical: cyclical sector + earnings volatility (5Y growth low/negative or TTM extreme)
    if is_cyclical_sector:
        # Truly cyclical only if earnings show volatility
        ttm_extreme = growth_ttm is not None and (growth_ttm < -30 or growth_ttm > 50)
        cagr_weak = growth_5y is None or growth_5y < 10
        if ttm_extreme or cagr_weak:
            return 'Cyclical', f'Cyclical sector ({sector}); 5Y CAGR {growth_5y}, TTM {growth_ttm}'

    # 4. Fast Grower: sustained >20% growth (5Y CAGR) AND recent confirms (TTM >15%)
    if growth_5y is not None and growth_5y >= 20:
        if growth_ttm is None or growth_ttm > 15:
            return 'Fast', f'5Y CAGR {growth_5y:.1f}%, TTM {growth_ttm}'

    # Strong recent growth even if 5Y missing
    if growth_ttm is not None and growth_ttm >= 25 and (rev_growth_ttm or 0) >= 15:
        return 'Fast', f'TTM growth {growth_ttm:.0f}% with revenue +{rev_growth_ttm:.0f}%'

    # 5. Stalwart: stable mid-cap+ growth 8-15%, decent ROE, solid
    if growth_5y is not None and 8 <= growth_5y <= 18:
        if roe is not None and roe >= 12 and market_cap > 5_000_000_000_000:  # >5K tỷ
            return 'Stalwart', f'5Y CAGR {growth_5y:.1f}%, ROE {roe:.0f}%, large-cap'

    # 6. Slow Grower: low growth + dividend paying
    if growth_5y is not None and growth_5y < 8:
        if div_yield is not None and div_yield >= 4:
            return 'Slow', f'5Y CAGR {growth_5y:.1f}% with DivYield {div_yield:.1f}%'
        if growth_ttm is not None and growth_ttm < 8:
            return 'Slow', f'5Y CAGR {growth_5y:.1f}%, TTM {growth_ttm:.0f}%'

    # Fallback by remaining signals
    if growth_ttm is not None and growth_ttm > 15:
        return 'Fast', f'TTM growth {growth_ttm:.0f}% (no 5Y data)'
    if div_yield is not None and div_yield >= 5:
        return 'Slow', f'DivYield {div_yield:.1f}%'
    if is_cyclical_sector:
        return 'Cyclical', f'Cyclical sector ({sector}), insufficient growth data'
    if market_cap > 10_000_000_000_000 and roe and roe > 12:
        return 'Stalwart', f'Large-cap with ROE {roe:.0f}%'

    return 'Unknown', 'Insufficient data'


def main():
    fund = {}
    if FUND_FILE.exists():
        with open(FUND_FILE, newline='') as f:
            for row in csv.DictReader(f):
                fund[row['Company']] = row
    else:
        print(f'⚠ {FUND_FILE} not found — run update_fundamentals.py first.')
        return

    insight = {}
    if INSIGHT_FILE.exists():
        with open(INSIGHT_FILE, newline='') as f:
            for row in csv.DictReader(f):
                insight[row['Company']] = row

    rows = []
    for ticker, frow in sorted(fund.items()):
        merged = {**(insight.get(ticker, {})), **frow}
        category, reason = classify(merged)
        rows.append({
            'Company': ticker,
            'Lynch_Category': category,
            'Reason': reason,
            'Sector': frow.get('Sector_VCI') or frow.get('Sector_Simplize') or '',
            'NetProfit_5Y_CAGR': frow.get('NetProfit_5Y_CAGR') or '',
            'NetProfit_Growth_TTM': frow.get('NetProfit_Growth_TTM') or '',
            'ROE_TTM': frow.get('ROE_TTM') or '',
            'Dividend_Yield': frow.get('Dividend_Yield') or '',
            'P/B': insight.get(ticker, {}).get('P/B') or '',
            'P/E': insight.get(ticker, {}).get('P/E') or '',
        })

    with open(OUT_FILE, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    counts = {}
    for r in rows:
        counts[r['Lynch_Category']] = counts.get(r['Lynch_Category'], 0) + 1
    print(f'Classified {len(rows)} companies → {OUT_FILE}')
    for cat in ['Fast', 'Stalwart', 'Slow', 'Cyclical', 'Turnaround', 'Asset', 'Unknown']:
        if cat in counts:
            print(f'  {cat:12s} {counts[cat]:3d}')


if __name__ == '__main__':
    main()
