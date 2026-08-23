"""
Stock Analysis Report Generator (Vietnamese) — v2.

Reads:
  data/companies_insight.csv      — quantitative (price, momentum, P/E, P/B)
  data/companies_fundamental.csv  — fundamentals + VN-specific (ROE, growth, foreign room)
  data/companies_qualitative.csv  — outlook, drivers, risks (from CTCK reports)
  data/companies_lynch.csv        — Peter Lynch category
  data/snapshots/*.csv            — last week's output for revision tracking

Writes:
  data/stock_analysis_output_vn.csv
  simple/docs/stock_analysis_report_vn.md

Scoring (100% total):
  Quality          25%   ROE + Growth + Margin + Debt + FCF + DivYield + Liquidity
  Valuation        20%   P/E vs sector, P/E percentile, P/B vs sector, PEG
  Outlook          35%   1Y (20%) + 3Y (10%) + revision (5%)
  Cash flow / Mom  15%   Foreign room/flow + Momentum + Breakout
  Upside           5%    Target price consensus

Hard filters (set tier = X):
  - Avg liquidity < 500M VND/day
  - Free float < 10%
  - PE < -50 (deep losses) AND no turnaround signal

Lynch adjustments (multiplicative on final score):
  - Cyclical: ×1.1 if margin recovering & 5Y CAGR negative; ×0.7 if margins peaking
  - Fast: ×1.10 if PEG <1
  - Asset: ×1.10 if P/B <0.7
  - Slow: ×0.85 if DivYield <4%
"""

import csv
import math
import shutil
import statistics
from dataclasses import dataclass, field
from datetime import date
from itertools import combinations
from pathlib import Path

_BASE = Path(__file__).resolve().parent.parent

QUANT_PATH    = _BASE / 'data' / 'companies_insight.csv'
FUND_PATH     = _BASE / 'data' / 'companies_fundamental.csv'
QUAL_PATH     = _BASE / 'data' / 'companies_qualitative.csv'
LYNCH_PATH    = _BASE / 'data' / 'companies_lynch.csv'
SNAPSHOT_DIR  = _BASE / 'data' / 'snapshots'
CSV_OUT       = _BASE / 'data' / 'stock_analysis_output_vn.csv'
MD_OUT        = Path(__file__).resolve().parent / 'docs' / 'stock_analysis_report_vn.md'
NETPROFIT_ANNUAL_PATH    = _BASE / 'data' / 'netprofit_history_annual.csv'
NETPROFIT_QUARTERLY_PATH = _BASE / 'data' / 'netprofit_history_quarterly.csv'


# ─── Weights ─────────────────────────────────────────────────────────────────
WEIGHTS = {
    # Quality (19%)
    'q_roe':          0.03,   # giảm từ 0.06 — risk-tolerant profile ưu tiên upside hơn ROE ổn định
    'q_growth':       0.06,
    'q_margin':       0.04,
    'q_debt':         0.03,
    'q_dividend':     0.02,
    'q_liquidity':    0.01,
    # Valuation (18%)
    'v_pe_sector':    0.035,
    'v_pe_market':   0.075,
    'v_pb_sector':    0.02,
    'v_pb_market':    0.02,
    'v_peg_market':   0.03,
    # Outlook (25%)
    'o_1y':           0.13,
    'o_3y':           0.08,
    'o_revision':     0.04,
    # Catalyst & Structural Risk (13%) — forward events + meta-threats
    'catalyst':       0.08,
    'risk':           0.05,    # higher score = lower structural risk
    # Cash flow / Momentum (17%)
    'm_foreign':      0.04,
    'm_momentum':     0.06,   # giảm từ 0.08 — risk-tolerant, ưu tiên upside > momentum ngắn hạn
    'm_breakout':     0.03,
    'm_relative':     0.02,    # rank within sector by 3M return
    # Upside (10%)
    'upside':         0.10,   # tăng từ 0.08 — risk-tolerant, ưu tiên upside > stability
}
assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-6, f'Weights sum != 1.0: {sum(WEIGHTS.values())}'

# VCI sector (English, used for grouping & scoring) → Vietnamese for display.
# Add new VCI sectors here as needed; unmapped sectors fall through unchanged.
SECTOR_VI = {
    'Banks':                       'Ngân hàng',
    'Real Estate':                 'Bất động sản',
    'Basic Resources':             'Nguyên vật liệu',
    'Oil & Gas':                   'Dầu khí',
    'Food & Beverage':             'Thực phẩm & Đồ uống',
    'Construction & Materials':    'Xây dựng & Vật liệu',
    'Travel & Leisure':            'Du lịch & Giải trí',
    'Financial Services':          'Dịch vụ tài chính',
    'Industrial Goods & Services': 'Hàng & DV công nghiệp',
    'Utilities':                   'Tiện ích',
    'Chemicals':                   'Hóa chất',
    'Personal & Household Goods':  'Hàng tiêu dùng cá nhân',
    'Health Care':                 'Y tế',
    'Insurance':                   'Bảo hiểm',
    'Automobiles & Parts':         'Ô tô & Phụ tùng',
    'Retail':                      'Bán lẻ',
    'Technology':                  'Công nghệ',
    'Media':                       'Truyền thông',
    'Telecommunications':          'Viễn thông',
}


def sector_vi(sector_en: str) -> str:
    """Translate VCI English sector to Vietnamese for report display."""
    if not sector_en:
        return '—'
    return SECTOR_VI.get(sector_en.strip(), sector_en)


CYCLE_SCORE = {'Trough': 9.0, 'Early': 8.0, 'Mid': 6.0, 'Late': 4.0, 'Peak': 2.0}

TIER_THRESHOLDS = [
    (8.0, 'S'),
    (7.0, 'A'),
    (6.0, 'B'),
    (5.0, 'C'),
    (0.0, 'D'),
]


@dataclass
class Stock:
    ticker: str
    # quantitative
    pe: float = 0.0
    pb: float = 0.0
    fund_count: int = 0
    analysis_target: float = 0.0
    current_price: float = 0.0
    delta_ma200: float = 0.0
    predict_upside: float = -1.0
    return_1w: float = 0.0
    return_1m: float = 0.0
    return_3m: float = 0.0
    return_6m: float = 0.0
    rsi_14: float = 50.0
    breakout_score: float = 5.0   # 1-10 quality score (5=neutral, 8+=strong breakout)
    consolidation_days: int = 0
    volume_ratio: float = 0.0
    # fundamentals
    roe: float | None = None
    roa: float | None = None
    gross_margin: float | None = None
    net_margin: float | None = None
    debt_to_equity: float | None = None
    revenue_growth_ttm: float | None = None
    netprofit_growth_ttm: float | None = None
    netprofit_5y_cagr: float | None = None
    revenue_5y_cagr: float | None = None
    dividend_yield: float | None = None
    eps_ttm: float | None = None
    ev_ebitda: float | None = None
    market_cap: float = 0.0
    free_float_pct: float | None = None
    foreign_pct: float | None = None
    foreign_max_pct: float | None = None
    foreign_room_remaining: float | None = None
    avg_liquidity_vnd: float = 0.0
    is_bank: bool = False
    sector: str = ''
    sector_vi: str = ''
    buy_count: int = 0
    hold_count: int = 0
    sell_count: int = 0
    target_price_avg: float = 0.0
    # qualitative
    outlook_1y: int = 0
    outlook_3y: int = 0
    growth_drivers: str = ''
    key_risks: str = ''
    has_qualitative: bool = False
    eps_growth_forecast_pct: float | None = None  # forward LNST growth %, used for PEG
    catalyst_score: float | None = None         # 1-10, forward events not in EPS
    catalyst_reason: str = ''
    structural_risk_score: float | None = None  # 1-10, higher = safer (less disruption risk)
    structural_risk_reason: str = ''
    # Lynch
    lynch_category: str = 'Unknown'
    lynch_reason: str = ''
    lynch_overridden: bool = False  # True if AI overrode rule-based
    cycle_position: str = ''        # Trough/Early/Mid/Late/Peak (from ai-cycle)
    # revision (week-over-week)
    prev_total_score: float = 0.0
    prev_outlook_1y: int = 0
    prev_tier: str = ''
    score_revision: float = 0.0
    outlook_revision: int = 0
    # scores
    q_roe_s: float = 5.0
    q_growth_s: float = 5.0
    q_margin_s: float = 5.0
    q_debt_s: float = 5.0
    q_dividend_s: float = 5.0
    q_liquidity_s: float = 5.0
    v_pe_sector_s: float = 5.0
    v_pe_market_s: float = 5.0
    v_pb_sector_s: float = 5.0
    v_pb_market_s: float = 5.0
    peg_ratio: float | None = None
    v_peg_sector_s: float = 5.0
    v_peg_market_s: float = 5.0
    o_1y_s: float = 5.0
    o_3y_s: float = 5.0
    o_revision_s: float = 5.0
    catalyst_s: float = 5.0
    risk_s: float = 5.0
    m_foreign_s: float = 5.0
    m_momentum_s: float = 5.0
    m_breakout_s: float = 5.0
    m_relative_s: float = 5.0
    upside_s: float = 5.0
    # final
    base_score: float = 0.0
    lynch_multiplier: float = 1.0
    divergence_multiplier: float = 1.0
    total_score: float = 0.0
    tier: str = 'D'
    alert: str = ''           # '' | 'WATCH' | 'STOP LOSS' — tách rời khỏi conviction score
    alert_reason: str = ''
    flags: list = field(default_factory=list)


# ─── Helpers ─────────────────────────────────────────────────────────────────

def clamp(val: float, lo: float = 1.0, hi: float = 10.0) -> float:
    return max(lo, min(hi, val))


def _f(v, default=None):
    if v is None or v == '' or str(v).lower() == 'none':
        return default
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _i(v, default=0):
    f = _f(v, None)
    return int(f) if f is not None else default


# ─── Loaders ─────────────────────────────────────────────────────────────────

def load_quantitative(path: Path) -> dict[str, Stock]:
    out = {}
    if not path.exists():
        print(f'⚠ {path} missing')
        return out
    with open(path, newline='') as f:
        for row in csv.DictReader(f):
            t = row.get('Company', '').strip()
            if not t:
                continue
            s = Stock(ticker=t)
            s.pe = _f(row.get('P/E'), 0) or 0
            s.pb = _f(row.get('P/B'), 0) or 0
            s.fund_count = _i(row.get('Fund'))
            s.analysis_target = _f(row.get('Analysis'), 0) or 0
            s.current_price = _f(row.get('Current Price'), 0) or 0
            s.delta_ma200 = _f(row.get('Delta MA 200'), 0) or 0
            s.predict_upside = _f(row.get('Predict Upside'), -1.0)
            s.return_1w = _f(row.get('Return 1W'), 0) or 0
            s.return_1m = _f(row.get('Return 1M'), 0) or 0
            s.return_3m = _f(row.get('Return 3M'), 0) or 0
            s.return_6m = _f(row.get('Return 6M'), 0) or 0
            s.rsi_14 = _f(row.get('RSI 14'), 50) or 50
            # Breakout column: float 1-10 (new format) or 'True'/'False' (legacy)
            br = row.get('Breakout', '')
            br_str = str(br).strip().lower()
            if br_str in ('true', 'false'):  # legacy bool format
                s.breakout_score = 8.5 if br_str == 'true' else 5.0
            else:
                s.breakout_score = _f(br, 5.0) or 5.0
            s.consolidation_days = _i(row.get('Consolidation Days'))
            s.volume_ratio = _f(row.get('Volume Ratio'), 0) or 0
            out[t] = s
    return out


def merge_fundamentals(stocks: dict[str, Stock], path: Path):
    if not path.exists():
        print(f'⚠ {path} missing — fundamentals will be empty')
        return
    with open(path, newline='') as f:
        for row in csv.DictReader(f):
            t = row.get('Company', '').strip()
            s = stocks.get(t)
            if s is None:
                continue
            s.roe = _f(row.get('ROE_TTM'))
            s.roa = _f(row.get('ROA_TTM'))
            s.gross_margin = _f(row.get('Gross_Margin'))
            s.net_margin = _f(row.get('Net_Margin'))
            s.debt_to_equity = _f(row.get('Debt_to_Equity'))
            s.revenue_growth_ttm = _f(row.get('Revenue_Growth_TTM'))
            s.netprofit_growth_ttm = _f(row.get('NetProfit_Growth_TTM'))
            s.netprofit_5y_cagr = _f(row.get('NetProfit_5Y_CAGR'))
            s.revenue_5y_cagr = _f(row.get('Revenue_5Y_CAGR'))
            s.dividend_yield = _f(row.get('Dividend_Yield'))
            s.eps_ttm = _f(row.get('EPS_TTM'))
            s.ev_ebitda = _f(row.get('EV_EBITDA'))
            s.market_cap = _f(row.get('Market_Cap'), 0) or _f(row.get('Market_Cap_VCI'), 0) or 0
            s.free_float_pct = _f(row.get('Free_Float_Pct')) or _f(row.get('Free_Float_VCI'))
            s.foreign_pct = _f(row.get('Foreign_Pct'))
            s.foreign_max_pct = _f(row.get('Foreign_Max_Pct'))
            s.foreign_room_remaining = _f(row.get('Foreign_Room_Remaining_Pct'))
            s.avg_liquidity_vnd = _f(row.get('Avg_Match_Value_1M_VND'), 0) or 0
            is_bank_str = str(row.get('Is_Bank', '')).strip().lower()
            s.is_bank = is_bank_str == 'true'
            s.sector = row.get('Sector_VCI') or row.get('Sector_Simplize') or ''
            s.sector_vi = row.get('Sector_Simplize') or ''
            s.buy_count = _i(row.get('Buy_Count'))
            s.hold_count = _i(row.get('Hold_Count'))
            s.sell_count = _i(row.get('Sell_Count'))
            s.target_price_avg = _f(row.get('Target_Price_Avg'), 0) or 0


def merge_qualitative(stocks: dict[str, Stock], path: Path):
    """Apply AI-curated overlay. Must be called AFTER merge_lynch so that
    Lynch_Override here wins over rule-based classification."""
    if not path.exists():
        print(f'⚠ {path} missing — qualitative will be empty')
        return
    with open(path, newline='') as f:
        for row in csv.DictReader(f):
            t = row.get('Ticker', '').strip()
            s = stocks.get(t)
            if s is None:
                continue
            s.outlook_1y = _i(row.get('Outlook_1Y'))
            s.outlook_3y = _i(row.get('Outlook_3Y'))
            s.growth_drivers = (row.get('Growth_Drivers') or '').strip()
            s.key_risks = (row.get('Key_Risks') or '').strip()
            # Prefer Simplize recency-weighted target price over VCI simple average
            simplize_tp = _f(row.get('Target_Price'))
            if simplize_tp and simplize_tp > 0:
                s.target_price_avg = simplize_tp
            sec = (row.get('Sector') or '').strip()
            if sec and not s.sector_vi:
                s.sector_vi = sec
            # Phase-4 fields (override rule-based Lynch from earlier merge)
            override = (row.get('Lynch_Override') or '').strip()
            if override:
                s.lynch_category = override
                s.lynch_overridden = True
                lynch_reason = (row.get('Lynch_Reason') or '').strip()
                if lynch_reason:
                    s.lynch_reason = f'(AI override) {lynch_reason}'
            cycle = (row.get('Cycle_Position') or '').strip()
            if cycle:
                s.cycle_position = cycle
                s.lynch_reason = (s.lynch_reason + f' | Cycle: {cycle}').strip(' |')
            eps_fc = _f(row.get('EPS_Forecast_2026'))
            if eps_fc:
                # Use as forward EPS for refined PEG / upside if needed
                pass
            s.has_qualitative = bool(s.outlook_1y or s.outlook_3y)
            eps_g = _f(row.get('EPS_Growth_Forecast_Pct'))
            if eps_g is not None and -100 < eps_g < 2000:
                s.eps_growth_forecast_pct = eps_g
            cat_s = _f(row.get('Catalyst_Score'))
            if cat_s is not None and 1 <= cat_s <= 10:
                s.catalyst_score = cat_s
            s.catalyst_reason = (row.get('Catalyst_Reason') or '').strip()
            risk_s = _f(row.get('Structural_Risk_Score'))
            if risk_s is not None and 1 <= risk_s <= 10:
                s.structural_risk_score = risk_s
            s.structural_risk_reason = (row.get('Structural_Risk_Reason') or '').strip()

            _warn_malformed_qualitative_row(t, row)


# Fields expected to hold a short number (or be empty) — if they hold long free text
# instead, the row is almost certainly column-shifted by an unescaped comma inside a
# free-text field elsewhere on the same CSV line (e.g. "1,240 tỷ" instead of "1.240 tỷ").
# See analyze/docs/known_scoring_bugs.md #7 for a worked example (SAS/FCN/HHP/HNG/VLB).
_QUAL_NUMERIC_FIELDS = ['Outlook_1Y', 'Outlook_3Y', 'Target_Price', 'EPS_Growth_Forecast_Pct',
                         'EPS_Forecast_2026', 'Catalyst_Score', 'Structural_Risk_Score']
_QUAL_LYNCH_ENUM = {'', 'Fast', 'Stalwart', 'Slow', 'Cyclical', 'Turnaround', 'Asset'}
_QUAL_CYCLE_ENUM = {'', 'Trough', 'Early', 'Mid', 'Late', 'Peak'}


def _warn_malformed_qualitative_row(ticker: str, row: dict) -> None:
    for field in _QUAL_NUMERIC_FIELDS:
        v = (row.get(field) or '').strip()
        if v and not v.replace('.', '').replace('-', '').isdigit():
            print(f'⚠ {ticker}: field {field!r} chứa text bất thường ({v[:40]!r}...) '
                  f'— khả năng dòng bị lệch cột do dấu phẩy chưa escape trong companies_qualitative.csv')
    if (row.get('Lynch_Override') or '').strip() not in _QUAL_LYNCH_ENUM:
        print(f'⚠ {ticker}: Lynch_Override={row.get("Lynch_Override")!r} không nằm trong enum hợp lệ')
    if (row.get('Cycle_Position') or '').strip() not in _QUAL_CYCLE_ENUM:
        print(f'⚠ {ticker}: Cycle_Position={row.get("Cycle_Position")!r} không nằm trong enum hợp lệ')


def merge_lynch(stocks: dict[str, Stock], path: Path):
    """Load rule-based Lynch baseline. Must be called BEFORE merge_qualitative
    so that AI overrides (Lynch_Override) win."""
    if not path.exists():
        return
    with open(path, newline='') as f:
        for row in csv.DictReader(f):
            t = row.get('Company', '').strip()
            s = stocks.get(t)
            if s is None:
                continue
            s.lynch_category = (row.get('Lynch_Category') or 'Unknown').strip() or 'Unknown'
            s.lynch_reason = (row.get('Reason') or '').strip()


def merge_previous_snapshot(stocks: dict[str, Stock]):
    """Find most recent snapshot in data/snapshots/ before today's ISO week."""
    if not SNAPSHOT_DIR.exists():
        return
    today = date.today()
    iso_year, iso_week, _ = today.isocalendar()
    snaps = sorted(p for p in SNAPSHOT_DIR.glob('*.csv'))
    candidates = []
    for p in snaps:
        name = p.stem  # e.g. 2026-W18
        try:
            yr_str, wk_str = name.split('-W')
            y, w = int(yr_str), int(wk_str)
            if (y, w) < (iso_year, iso_week):
                candidates.append(p)
        except (ValueError, IndexError):
            continue
    if not candidates:
        return
    prev = candidates[-1]
    with open(prev, newline='') as f:
        for row in csv.DictReader(f):
            t = row.get('Ticker', '').strip()
            s = stocks.get(t)
            if s is None:
                continue
            s.prev_total_score = _f(row.get('Total Score'), 0) or 0
            s.prev_outlook_1y = _i(row.get('Outlook 1Y'))
            s.prev_tier = (row.get('Tier') or '').strip()


# ─── Smoothed growth (replaces vendor 5Y CAGR / TTM growth where computable) ──

def _load_netprofit_annual(path: Path) -> dict[str, dict[int, float]]:
    out: dict[str, dict[int, float]] = {}
    if not path.exists():
        return out
    with open(path, newline='') as f:
        for row in csv.DictReader(f):
            t = row['Ticker']
            out.setdefault(t, {})[int(row['Year'])] = float(row['NetProfit_ThousandVND'])
    return out


def _load_netprofit_quarterly(path: Path) -> dict[str, dict[tuple[int, int], float]]:
    out: dict[str, dict[tuple[int, int], float]] = {}
    if not path.exists():
        return out
    with open(path, newline='') as f:
        for row in csv.DictReader(f):
            t = row['Ticker']
            out.setdefault(t, {})[(int(row['Year']), int(row['Quarter']))] = float(row['NetProfit_ThousandVND'])
    return out


def _theil_sen_cagr(annual: dict[int, float], window: int) -> float | None:
    """Median-of-pairwise-slopes CAGR on log(profit) over the trailing `window`
    years. Robust to a single spike/dip year within the window — unlike an
    endpoint-only CAGR (fully exposed to whichever year lands on either end)
    or an OLS regression (which a single extreme year can still dominate).
    Requires >=5 positive-profit years in the window; returns None otherwise
    (caller falls back to the vendor 5Y CAGR).
    """
    years = sorted(y for y, v in annual.items() if v > 0)
    if not years:
        return None
    years = [y for y in years if y >= years[-1] - window + 1]
    if len(years) < 5:
        return None
    logv = {y: math.log(annual[y]) for y in years}
    slopes = [(logv[b] - logv[a]) / (b - a) for a, b in combinations(years, 2)]
    return math.exp(statistics.median(slopes)) - 1.0


def _true_ttm_growth(quarterly: dict[tuple[int, int], float]) -> float | None:
    """Sum of trailing 4 quarters vs the 4 quarters before that — a real TTM
    comparison, unlike the vendor field (KBS `.ratio()`) which is suspected to
    be a single quarter's YoY rather than a genuine trailing-12-month sum
    (see analyze/docs/known_scoring_bugs.md). Requires 8 quarters of history.
    """
    quarters = sorted(quarterly.keys())
    if len(quarters) < 8:
        return None
    last_4q = sum(quarterly[q] for q in quarters[-4:])
    prior_4q = sum(quarterly[q] for q in quarters[-8:-4])
    if prior_4q <= 0:
        return None
    return last_4q / prior_4q - 1.0


def apply_smoothed_growth(stocks: dict[str, Stock]):
    """Override netprofit_5y_cagr / netprofit_growth_ttm with self-computed,
    smoothed values from data/netprofit_history_{annual,quarterly}.csv where
    there's enough history. Falls back silently to the existing vendor value
    (Simplize 5Y CAGR / KBS TTM growth) when data is insufficient — this
    includes banks, whose income-statement report template doesn't populate
    the CafeF/KBS net-profit line item used here.

    Window: 5 years for Cyclical/Turnaround (recent recovery trend matters
    more than a decade-old pre-crisis size — see CTD case in
    known_scoring_bugs.md, where a 10y window gave -14% CAGR just because
    the company is still smaller than a decade ago, not because the
    recovery isn't real), 7 years otherwise (more points dilute a single
    outlier year like HPG's 2021 spike, without reaching back into a
    materially different phase of the business).
    """
    annual_by_ticker = _load_netprofit_annual(NETPROFIT_ANNUAL_PATH)
    quarterly_by_ticker = _load_netprofit_quarterly(NETPROFIT_QUARTERLY_PATH)

    for s in stocks.values():
        annual = annual_by_ticker.get(s.ticker)
        if annual:
            window = 5 if s.lynch_category in ('Cyclical', 'Turnaround') else 7
            cagr = _theil_sen_cagr(annual, window)
            if cagr is not None:
                s.netprofit_5y_cagr = cagr * 100.0  # stored as percent, like the vendor field

        quarterly = quarterly_by_ticker.get(s.ticker)
        if quarterly:
            ttm = _true_ttm_growth(quarterly)
            if ttm is not None:
                s.netprofit_growth_ttm = ttm * 100.0


# ─── Scoring helpers ─────────────────────────────────────────────────────────

def percentile_map(values: list[tuple[str, float]], lower_is_better: bool = False) -> dict[str, float]:
    """Return ticker → percentile (0-1) where 1.0 = best, 0 = worst.

    The first item after sorting receives percentile 1.0, so we sort so that
    the BEST value comes first:
      - higher_is_better (default, e.g. ROE):    sort DESCENDING (highest first)
      - lower_is_better (e.g. P/E, D/E):         sort ASCENDING  (lowest first)
    """
    valid = [(t, v) for t, v in values if v is not None]
    if not valid:
        return {}
    # reverse=True → descending; we want descending when higher_is_better
    valid.sort(key=lambda x: x[1], reverse=not lower_is_better)
    n = len(valid)
    return {t: (n - 1 - rank) / max(1, n - 1) for rank, (t, _) in enumerate(valid)}


def score_from_pct(pct: float | None) -> float:
    if pct is None:
        return 5.0
    return clamp(1.0 + pct * 9.0)


def normalize_growth_score(g: float | None) -> float | None:
    """Map a growth rate (%) to a 1-10 score: 0%→3, 15%→7, 30%→9, 50%+→10.
    Negative growth →<3, floor 1.0 at -30% or worse. Shared by score_quality()
    (Q_Growth) and score_outlook() (Cyclical EPS-primary outlook)."""
    if g is None:
        return None
    if g <= -30: return 1.0
    if g < 0:    return 1.0 + (g + 30) / 30 * 2.0          # 1→3
    if g < 15:   return 3.0 + g / 15 * 4.0                  # 3→7
    if g < 30:   return 7.0 + (g - 15) / 15 * 2.0           # 7→9
    if g < 50:   return 9.0 + (g - 30) / 20 * 1.0           # 9→10
    return 10.0


# ─── Quality scoring ─────────────────────────────────────────────────────────

def score_quality(stocks: list[Stock]):
    """
    Score quality on 6 dimensions. Each dim returns 1-10.
    """
    # Group by sector for sector-relative ROE/margin (ROE/margin are structurally
    # different across sectors — banks/tech run high ROE, construction/utilities
    # run low ROE by business model, not by execution quality).
    by_sector: dict[str, list[Stock]] = {}
    for s in stocks:
        by_sector.setdefault(s.sector or 'Other', []).append(s)

    # ROE percentile within sector (higher = better)
    roe_pct = {}
    for sec, group in by_sector.items():
        m = percentile_map([(s.ticker, s.roe) for s in group if s.roe is not None])
        roe_pct.update(m)
    # Growth: blend 5Y CAGR (60%) + TTM (40%) with sane bounds
    growth_score = {}
    for s in stocks:
        g5 = s.netprofit_5y_cagr if s.netprofit_5y_cagr is not None else None
        gt = s.netprofit_growth_ttm if s.netprofit_growth_ttm is not None else None
        if g5 is None and gt is None:
            growth_score[s.ticker] = 5.0
            continue
        s5 = normalize_growth_score(g5)
        st = normalize_growth_score(gt)
        if s5 is None:
            growth_score[s.ticker] = st
        elif st is None:
            growth_score[s.ticker] = s5
        else:
            growth_score[s.ticker] = s5 * 0.6 + st * 0.4

    # Margin score: net margin percentile within sector (net margin is structurally
    # driven by industry economics, e.g. construction ~1-5% vs software ~20%+)
    margin_pct = {}
    for sec, group in by_sector.items():
        m = percentile_map([(s.ticker, s.net_margin) for s in group if s.net_margin is not None])
        margin_pct.update(m)

    # Debt: lower is better; banks excluded (set neutral 5). Sector-relative — leverage
    # is structurally different by business model (securities firms/real estate run
    # high D/E as normal financing, not as financial risk like manufacturers).
    de_pct = {}
    for sec, group in by_sector.items():
        m = percentile_map(
            [(s.ticker, s.debt_to_equity) for s in group if not s.is_bank and s.debt_to_equity is not None],
            lower_is_better=True,
        )
        de_pct.update(m)

    # Liquidity: log scale because of huge variance, score 1-10 by VND/day buckets
    def liq_score(v):
        if v <= 0:           return 1.0
        if v < 500e6:        return 1.0     # filter — but keep score
        if v < 1e9:          return 3.0
        if v < 5e9:          return 5.0
        if v < 20e9:         return 7.0
        if v < 100e9:        return 8.5
        return 10.0

    for s in stocks:
        s.q_roe_s = score_from_pct(roe_pct.get(s.ticker)) if s.roe is not None else 5.0
        s.q_growth_s = clamp(growth_score.get(s.ticker, 5.0))
        s.q_margin_s = score_from_pct(margin_pct.get(s.ticker)) if s.net_margin is not None else 5.0
        s.q_debt_s = score_from_pct(de_pct.get(s.ticker)) if (not s.is_bank and s.debt_to_equity is not None) else 5.0
        # Dividend: 0%→3, 4%→7, 8%+→10
        if s.dividend_yield is None:
            s.q_dividend_s = 5.0
        else:
            dy = s.dividend_yield
            if dy <= 0:    s.q_dividend_s = 3.0
            elif dy < 4:   s.q_dividend_s = 3.0 + dy * 1.0
            elif dy < 8:   s.q_dividend_s = 7.0 + (dy - 4) * 0.75
            else:          s.q_dividend_s = 10.0
        s.q_liquidity_s = liq_score(s.avg_liquidity_vnd)



# ─── Valuation scoring ───────────────────────────────────────────────────────

def score_valuation(stocks: list[Stock]):
    # Group by sector for relative valuation
    by_sector: dict[str, list[Stock]] = {}
    for s in stocks:
        by_sector.setdefault(s.sector or 'Other', []).append(s)

    # P/E percentile within sector (lower = better)
    sector_pe_pct = {}
    for sec, group in by_sector.items():
        m = percentile_map([(s.ticker, s.pe) for s in group if 0 < s.pe < 200], lower_is_better=True)
        sector_pe_pct.update(m)

    # P/B percentile within sector (lower = better)
    sector_pb_pct = {}
    for sec, group in by_sector.items():
        m = percentile_map([(s.ticker, s.pb) for s in group if s.pb > 0], lower_is_better=True)
        sector_pb_pct.update(m)

    # P/E vs cross-sectional whole market (complements sector_pe_pct — same pattern as
    # v_pb_sector/v_pb_market: a stock can be "cheap in-sector" but still expensive/cheap
    # relative to the whole market, and vice versa)
    cross_pe_pct = percentile_map([(s.ticker, s.pe) for s in stocks if 0 < s.pe < 200], lower_is_better=True)

    # P/B vs cross-sectional whole market (complements sector_pb_pct — some sectors trade
    # structurally below/above book value, so a stock can be "cheap in-sector" but still
    # expensive/cheap relative to the whole market, and vice versa)
    cross_pb_pct = percentile_map([(s.ticker, s.pb) for s in stocks if s.pb > 0], lower_is_better=True)

    # PEG = P/E / forward growth rate
    # Growth rate hierarchy (most to least reliable):
    #   1. eps_growth_forecast_pct  — AI-extracted 2026F forecast from CTCK reports
    #   2. netprofit_5y_cagr        — now a self-computed, outlier-robust CAGR
    #      (Theil-Sen over a trailing window — see apply_smoothed_growth()),
    #      not the old single-vendor-number, so no longer skipped by category.
    #   3. netprofit_growth_ttm     — last resort, also self-computed (true TTM)
    # Computed for EVERY category now (no more _PEG_SKIP): the original skip
    # existed because CAGR/TTM used to be unreliable vendor numbers for
    # Cyclical/Turnaround/Slow/Asset; apply_smoothed_growth() already fixed
    # that at the source, so gating PEG on top was redundant and was the
    # single biggest cause of PEG Score clumping at the 5.0 default (74% of
    # the universe — see analyze/docs/known_scoring_bugs.md).
    for s in stocks:
        if not (0 < s.pe < 200):
            s.peg_ratio = None
            continue
        g = None
        # 1. Forward forecast (most accurate — anchored to analyst estimates)
        if s.eps_growth_forecast_pct is not None and s.eps_growth_forecast_pct > 2:
            g = min(s.eps_growth_forecast_pct, 80.0)  # cap at 80% — extreme turnaround-like growth
        # 2. Self-computed CAGR (stable, outlier-robust — see apply_smoothed_growth)
        elif s.netprofit_5y_cagr and s.netprofit_5y_cagr > 5:
            g = min(s.netprofit_5y_cagr, 60.0)
        # 3. Self-computed true TTM growth (last resort, capped tightly)
        elif s.netprofit_growth_ttm and s.netprofit_growth_ttm > 5:
            g = min(s.netprofit_growth_ttm, 40.0)
        s.peg_ratio = (s.pe / g) if g else None

    # PEG percentile — sector + market, same pattern as V_PE/V_PB (lower PEG = better).
    # Replaces the old fixed Peter-Lynch-style thresholds (PEG<0.5→flat 10, >=2.0→flat 1),
    # which clamped ~12% of the universe to a single value because VN's structurally
    # low P/E environment puts most computable PEGs well under 0.5 — percentile
    # self-calibrates to whatever the actual distribution is, no more flat clamps.
    #
    # Only v_peg_market_s feeds into base_score (see WEIGHTS['v_peg_market']).
    # v_peg_sector_s is computed and exposed in the CSV for reference only —
    # PEG's "fair" growth-adjusted multiple isn't a sector-structural quantity
    # the way ROE/margin/D/E are (a company's growth expectations vary by
    # itself, not by industry membership), and sector percentile can actively
    # mislead: SSI (PEG 1.08, cheap in absolute terms) scored worse than VNM
    # (PEG 1.97, expensive) on sector alone, only because Financial Services
    # peers currently trade at unusually low PEG while F&B peers trade high —
    # see analyze/docs/known_scoring_bugs.md mục 13/14.
    sector_peg_pct = {}
    for sec, group in by_sector.items():
        m = percentile_map([(s.ticker, s.peg_ratio) for s in group if s.peg_ratio is not None], lower_is_better=True)
        sector_peg_pct.update(m)
    cross_peg_pct = percentile_map([(s.ticker, s.peg_ratio) for s in stocks if s.peg_ratio is not None], lower_is_better=True)

    for s in stocks:
        if s.peg_ratio is None:
            s.v_peg_sector_s = 5.0
            s.v_peg_market_s = 5.0
        else:
            s.v_peg_sector_s = score_from_pct(sector_peg_pct.get(s.ticker))
            s.v_peg_market_s = score_from_pct(cross_peg_pct.get(s.ticker))

        # Penalize negative P/E (loss-making) heavily
        if s.pe <= 0:
            s.v_pe_sector_s = 1.0
            s.v_pe_market_s = 1.0
            s.flags.append('PE âm (lỗ)')
        elif s.pe > 200:
            s.v_pe_sector_s = 1.5
            s.v_pe_market_s = 1.5
            s.flags.append('PE cực cao (>200)')
        else:
            s.v_pe_sector_s = score_from_pct(sector_pe_pct.get(s.ticker))
            s.v_pe_market_s = score_from_pct(cross_pe_pct.get(s.ticker))

        if s.pb <= 0:
            s.v_pb_sector_s = 3.0
            s.v_pb_market_s = 3.0
        else:
            s.v_pb_sector_s = score_from_pct(sector_pb_pct.get(s.ticker))
            s.v_pb_market_s = score_from_pct(cross_pb_pct.get(s.ticker))


# ─── Outlook scoring ─────────────────────────────────────────────────────────

CYCLICAL_CYCLE_NUDGE = {'Trough': 1.5, 'Early': 0.75, 'Mid': 0.0, 'Late': -0.75, 'Peak': -1.5}


def score_outlook(stocks: list[Stock]):
    # EPS forecast → Outlook_1Y score for Cyclical stocks, Cycle_Position as a
    # bounded secondary nudge (not the primary driver — see below for why).
    #
    # Previous design ("cycle is primary, EPS only a ±0.5 confirmation nudge
    # gated by phase — positive nudge only at Trough/Early, negative only at
    # Mid/Late/Peak") collapsed the ENTIRE positive-EPS range to an identical
    # score within a cycle phase: e.g. BSR (EPS forecast +362%) and QNS (+2.4%)
    # both "Late" scored 4.00; HPG (+42%) and SSI (+12%) both "Mid" scored
    # 6.00. Confirmed on the full universe (2026-08-23) — every Cyclical/Mid
    # or /Late or /Peak stock with EPS > -20% got zero nudge regardless of
    # magnitude, only strongly negative EPS (<-20%) ever moved the score.
    #
    # Flipped per user request: EPS forecast (normalized 1-10, same curve as
    # Q_Growth) is now the primary driver: it directly measures the earnings
    # inflection analysts expect this year, which is exactly what "Outlook 1Y"
    # is supposed to capture. Cycle_Position becomes a secondary, bounded
    # nudge (±0.75 to ±1.5, well under the 1-10 scale) — still penalizes
    # Late/Peak (cycle-top trap risk) and rewards Trough/Early (early-recovery
    # credit) without letting cycle phase alone override real EPS differences.
    for s in stocks:
        cat = s.lynch_category

        # ── Cyclical: EPS forecast primary, Cycle_Position secondary nudge ──
        if cat == 'Cyclical':
            cp = s.cycle_position
            eps = s.eps_growth_forecast_pct
            if eps is not None:
                raw_1y = normalize_growth_score(eps)
                raw_1y = clamp(raw_1y + CYCLICAL_CYCLE_NUDGE.get(cp, 0.0))
                if cp == 'Peak' and raw_1y >= 7.0:
                    s.flags.append('⚠ Cyclical Peak nhưng EPS vẫn cao — cẩn trọng bẫy đỉnh chu kỳ')
            elif cp in CYCLE_SCORE:
                # No EPS forecast — fall back to cycle-position-only (old primary signal)
                raw_1y = CYCLE_SCORE[cp]
            else:
                # No EPS forecast AND no Cycle_Position — fall back to AI outlook but cap at 7
                raw_1y = clamp(float(s.outlook_1y)) if s.outlook_1y > 0 else 5.0
                raw_1y = min(raw_1y, 7.0)
                s.flags.append('Cyclical: thiếu cả EPS forecast lẫn Cycle_Position — dùng AI outlook, cap 7')

        # ── Turnaround: EPS recovery + quality gate ──────────────────────
        elif cat == 'Turnaround':
            raw_1y = clamp(float(s.outlook_1y)) if s.outlook_1y > 0 else 5.0
            # Quality gate: turnaround needs real financial improvement, not just EPS bounce
            roe_ok = (s.roe or 0) >= 5.0
            # debt_to_equity is stored as a percent (e.g. 61.57 == 61.57%, i.e. 0.62x) —
            # threshold is D/E < 300% (3x leverage), not < 3.0 percentage points.
            debt_ok = s.is_bank or (s.debt_to_equity is None) or (s.debt_to_equity < 300.0)
            if not roe_ok or not debt_ok:
                raw_1y = min(raw_1y, 7.0)
                s.flags.append('Turnaround: chất lượng yếu — cap Outlook_1Y ≤ 7')

        # ── Asset Play: P/B drives value, EPS is secondary ───────────────
        elif cat == 'Asset':
            raw_1y = clamp(float(s.outlook_1y)) if s.outlook_1y > 0 else 5.0
            raw_1y = min(raw_1y, 7.0)  # forward EPS not the primary signal

        # ── Fast / Stalwart / Slow / Unknown: standard EPS-based ─────────
        else:
            raw_1y = clamp(float(s.outlook_1y)) if s.outlook_1y > 0 else 5.0

        # ── Analyst consensus cap (applies to all categories) ────────────
        total_recs = s.buy_count + s.hold_count + s.sell_count
        if total_recs >= 1:
            buy_ratio = s.buy_count / total_recs
            sell_ratio = s.sell_count / total_recs
            if s.target_price_avg > 0 and s.current_price > 0:
                target_up = (s.target_price_avg - s.current_price) / s.current_price
            else:
                target_up = None

            if s.buy_count == 0 and sell_ratio == 0:
                raw_1y = min(raw_1y, 7.0)
                if target_up is not None and target_up < 0.05:
                    raw_1y = min(raw_1y, 6.5)
            elif sell_ratio > 0.5:
                raw_1y = min(raw_1y, 5.0)
            elif buy_ratio < 0.25 and sell_ratio > 0.25:
                raw_1y = max(1.0, raw_1y - 1.0)

        s.o_1y_s = raw_1y
        s.o_3y_s = clamp(float(s.outlook_3y)) if s.outlook_3y > 0 else 5.0

        # Revision: week-over-week outlook change
        if s.prev_outlook_1y > 0 and s.outlook_1y > 0:
            s.outlook_revision = s.outlook_1y - s.prev_outlook_1y
            s.o_revision_s = clamp(5.0 + s.outlook_revision * 1.5)
        elif s.prev_total_score > 0:
            s.o_revision_s = 5.0
        else:
            s.o_revision_s = 5.0


# ─── Cash flow / Momentum scoring ────────────────────────────────────────────

def score_momentum_block(stocks: list[Stock]):
    for s in stocks:
        # Foreign room signal: more room remaining = better (room availability for upside)
        # But also: very tight room (<3%) = headwind; very loose (>40%) = neutral
        if s.foreign_room_remaining is None:
            s.m_foreign_s = 5.0
        else:
            r = s.foreign_room_remaining
            if r < 0.005:        s.m_foreign_s = 3.0  # nearly full
            elif r < 0.05:       s.m_foreign_s = 4.5
            elif r < 0.20:       s.m_foreign_s = 6.5
            elif r < 0.40:       s.m_foreign_s = 7.5
            else:                s.m_foreign_s = 8.0

        # Momentum (same as v1 but condensed)
        weighted_return = s.return_1m * 0.5 + s.return_3m * 0.3 + s.return_6m * 0.2
        if weighted_return < -0.20:    ret_s = 1.0
        elif weighted_return < -0.10:  ret_s = 1.0 + (weighted_return + 0.20) * 20.0
        elif weighted_return < 0.0:    ret_s = 3.0 + (weighted_return + 0.10) * 30.0
        elif weighted_return < 0.10:   ret_s = 6.0 + weighted_return * 30.0
        elif weighted_return < 0.20:   ret_s = 9.0 + (weighted_return - 0.10) * 5.0
        elif weighted_return < 0.30:   ret_s = 9.5 - (weighted_return - 0.20) * 15.0
        elif weighted_return < 0.50:   ret_s = 8.0 - (weighted_return - 0.30) * 20.0
        else:                          ret_s = max(2.0, 4.0 - (weighted_return - 0.50) * 10.0)

        # RSI sweet spot 40-60
        rsi = s.rsi_14
        if rsi < 20:    rsi_s = 2.0
        elif rsi < 30:  rsi_s = 2.0 + (rsi - 20) * 0.30
        elif rsi < 40:  rsi_s = 5.0 + (rsi - 30) * 0.35
        elif rsi < 60:  rsi_s = 8.5 + (rsi - 40) * 0.05
        elif rsi < 70:  rsi_s = 9.5 - (rsi - 60) * 0.30
        elif rsi < 80:  rsi_s = 6.5 - (rsi - 70) * 0.45
        else:           rsi_s = max(1.0, 2.0 - (rsi - 80) * 0.10)

        base = ret_s * 0.55 + rsi_s * 0.45
        # Penalties
        if rsi > 70 and weighted_return > 0.20:
            overheat = (rsi - 70) / 30.0 * (weighted_return - 0.20) / 0.30
            base *= (1.0 - min(0.25, overheat))
        if s.return_1w > 0.1:
            base *= (1.0 - min(0.30, (s.return_1w - 0.1) * 3.0))
        max_med = max(s.return_3m, s.return_6m)
        if max_med > 0.25:
            base *= (1.0 - min(0.40, (max_med - 0.25) * 2.0))
        s.m_momentum_s = clamp(base)

        # Breakout score (1-10) used directly. Flag emitted only for strong setups.
        s.m_breakout_s = clamp(s.breakout_score)
        if s.breakout_score >= 8.0:
            s.flags.append(f'🚀 Breakout mạnh ({s.breakout_score:.1f}/10, {s.consolidation_days}d, vol {s.volume_ratio:.1f}x)')
        elif s.breakout_score >= 6.5:
            s.flags.append(f'Setup breakout ({s.breakout_score:.1f}/10, {s.consolidation_days}d)')
        elif s.breakout_score < 4.0:
            s.flags.append(f'⚠ Phá vùng tích lũy yếu ({s.breakout_score:.1f}/10)')

    # Relative strength: rank within sector by 3M return — captures market wisdom
    by_sector: dict[str, list[Stock]] = {}
    for s in stocks:
        by_sector.setdefault(s.sector or 'Other', []).append(s)
    for sec, group in by_sector.items():
        if len(group) < 3:
            for s in group:
                s.m_relative_s = 5.0
            continue
        ranked = sorted(group, key=lambda x: x.return_3m, reverse=True)
        n = len(ranked)
        for i, s in enumerate(ranked):
            # Top → 9-10, middle → 5, bottom → 1-2
            pct = 1.0 - (i / max(1, n - 1))
            s.m_relative_s = clamp(1.0 + pct * 9.0)


def score_catalyst_and_risk(stocks: list[Stock]):
    """Catalyst & Structural Risk: load from qualitative CSV. Default 5 (neutral).
    - catalyst_score: forward events not yet in EPS (10=imminent + concrete + large)
    - structural_risk_score: meta-threats (10=safe, 1=existential disruption)
    """
    for s in stocks:
        s.catalyst_s = clamp(s.catalyst_score) if s.catalyst_score is not None else 5.0
        s.risk_s = clamp(s.structural_risk_score) if s.structural_risk_score is not None else 5.0


def apply_divergence_detector(stocks: list[Stock]):
    """Multipliers that adjust for analyst-vs-market signals & catalyst-risk interaction.
    Applied AFTER base_score + lynch_multiplier, BEFORE final clamp.
    """
    # Market-wide correction baseline: with 181 mã, median Return_6M can itself be
    # deeply negative (e.g. -13.3% observed 2026-08-23, 69.6% of the universe down
    # >5%) — a broad market correction, not company-specific news. Using absolute
    # return_6m as the "divergence" signal would flag most of the market for simply
    # moving with it. Use EXCESS decline vs the market median instead, so only
    # stocks underperforming the broader market (not just falling with it) count.
    r6m_values = [s.return_6m for s in stocks if s.return_6m is not None]
    market_median_r6m = statistics.median(r6m_values) if r6m_values else 0.0

    for s in stocks:
        mult = 1.0
        excess_decline = s.return_6m - market_median_r6m  # negative = underperforming market

        # Analyst-Market divergence: bullish AI/analyst score but market selling
        # → market is processing risk that hasn't appeared in reports yet.
        # Continuous in both dims (outlook bullishness × excess decline vs market).
        # Threshold raised 5%→10%: 5% is noise-level in an emerging market where
        # a market-wide correction alone can move most stocks past 5%. Penalty
        # scale also reduced (cap 0.3→0.2, coefficient 0.5→0.35) since the old
        # calibration, combined with the 5% threshold, over-penalized stocks that
        # were simply falling in line with a broad correction (see
        # analyze/docs/known_scoring_bugs.md mục 16).
        bullish = max(0.0, s.outlook_1y - 6.0)                 # 0 at outlook<=6, up to 4 at outlook=10
        decline = max(0.0, -excess_decline - 0.10)             # 0 until underperforming market by >10%
        divergence_penalty = min(0.20, bullish * decline * 0.35)
        if divergence_penalty > 0.005:
            mult *= (1.0 - divergence_penalty)
            s.flags.append(f'⚠ Phân kỳ analyst-market (1Y={s.outlook_1y}, 6M={s.return_6m:.0%}, so thị trường={excess_decline:.0%}, penalty=-{divergence_penalty:.0%})')

        # Catalyst-Risk convergence: catalyst tốt nhưng có structural threat
        if s.catalyst_score and s.catalyst_score >= 8 and s.structural_risk_score and s.structural_risk_score <= 4:
            mult *= 0.93
            s.flags.append('⚠ Catalyst mạnh nhưng structural risk cao')

        # Strong conviction: FA + catalyst + market đồng thuận
        if (s.outlook_1y >= 8
            and s.catalyst_score and s.catalyst_score >= 7
            and s.return_3m > 0.10):
            mult *= 1.05
            s.flags.append('🎯 Conviction mạnh (FA + catalyst + market)')

        # Story bear: risk cao + underperform thị trường mạnh → meta-thesis đang hiện thực
        # (excess vs market, not absolute — same reasoning as the rule above)
        if s.structural_risk_score and s.structural_risk_score <= 3 and excess_decline < -0.10:
            mult *= 0.90
            s.flags.append('⚠ Structural risk thực hiện (risk thấp + underperform thị trường)')

        s.divergence_multiplier = mult


def compute_alerts(stocks: list[Stock]):
    """Tín hiệu nguy hiểm thuần technical — KHÔNG ảnh hưởng total_score (conviction).
    Mục đích: cảnh báo user xem xét stop loss/giảm position cho mã đang nắm,
    tách rời khỏi judgment "có nên mua mới không".

    Momentum-reversal alert chỉ fire khi R3M còn dương = uptrend vừa gãy, còn
    cơ hội cắt kịp. Nếu R3M đã âm → drop đã qua 1-2 tháng, cắt giờ là chốt đáy
    → giữ chờ chu kỳ sau, không alert.

    Structural risk và sharp weekly drop fire bất kể cycle (thesis-broken / news event).

    Levels:
    - STOP LOSS: tín hiệu đảo chiều mạnh, recommend exit hoặc trim
    - WATCH:     early warning, monitor sát tuần tới
    """
    for s in stocks:
        late_med = max(s.return_3m, s.return_6m)
        # Fresh reversal gate: R3M còn dương = uptrend mới gãy.
        fresh = s.return_3m > 0

        # Tier 1: STOP LOSS — đảo chiều rõ rệt (fresh)
        if fresh and s.return_1m < -0.05 and late_med > 0.20:
            s.alert = 'STOP LOSS'
            s.alert_reason = f'R1M {s.return_1m:+.0%} sau R3M/R6M +{late_med*100:.0f}% — đảo chiều'
        elif s.structural_risk_score and s.structural_risk_score <= 3 and s.return_6m < -0.15:
            s.alert = 'STOP LOSS'
            s.alert_reason = f'Structural risk thực hiện (R6M {s.return_6m:.0%}, risk={s.structural_risk_score:.0f})'
        # Tier 2: WATCH — early warning (fresh)
        elif fresh and s.return_1m < -0.03 and late_med > 0.20:
            s.alert = 'WATCH'
            s.alert_reason = f'R1M {s.return_1m:+.0%} sau +{late_med*100:.0f}% — momentum chậm lại'
        elif fresh and s.return_1m < 0 and late_med > 0.30:
            s.alert = 'WATCH'
            s.alert_reason = f'R1M {s.return_1m:+.0%} sau +{late_med*100:.0f}% — có thể đỉnh'
        elif s.return_1w < -0.07:
            s.alert = 'WATCH'
            s.alert_reason = f'R1W {s.return_1w:+.0%} — biến động mạnh tuần qua'


def score_upside(stocks: list[Stock]):
    for s in stocks:
        # Prefer Target_Price_Avg from CTCK consensus over single-source upside
        if s.target_price_avg > 0 and s.current_price > 0:
            up = (s.target_price_avg - s.current_price) / s.current_price
        else:
            up = s.predict_upside

        if up <= -1 or up < -0.5:
            s.upside_s = 5.0
            s.flags.append('Thiếu dữ liệu upside')
            continue
        if up > 0.5:
            s.flags.append(f'Upside cao ({up:.0%})')
        s.upside_s = clamp(5.0 + up * 12.0)


# ─── Dispersion normalization ────────────────────────────────────────────────
# Some score components are weighted as if they had the same spread as the
# percentile-based ones (std ~2.0-2.9), but their raw formulas compress most
# stocks into a narrow band (std 1.1-1.6) — their WEIGHT is nominal, actual
# influence on ranking is w_i * std_i, so a compressed field with a "big"
# weight barely moves the ranking while a wide field with a "small" weight
# dominates. Fix: re-express these fields as tie-aware percentile ranks
# (average rank for ties, like percentile_map but without collapsing ties
# into arbitrary order) so std converges to the same ~2.0-2.9 band as every
# other component and the configured weight means what it says.
#
# Only applied to fields where the compression comes from the FORMULA
# (m_momentum_s, m_breakout_s: continuous, 120-148 distinct values already —
# normalizing spreads out real variation) or from a genuinely graded AI
# rating (catalyst_s, risk_s, o_3y_s: 6-8 distinct values, each with dozens
# of stocks — ties are real and preserved by the average-rank percentile).
#
# Deliberately EXCLUDED: o_revision_s (89% of the universe is exactly 5.0
# because most stocks simply had no outlook revision this week — that IS
# the signal, not noise to spread out) and m_foreign_s (51% at the same
# bucket because foreign room is genuinely unrestricted for most VN stocks
# — same reasoning). Normalizing either would fabricate rank differences
# between stocks with literally identical underlying data.
NORMALIZE_DISPERSION_FIELDS = ['catalyst_s', 'risk_s', 'o_3y_s', 'm_momentum_s', 'm_breakout_s']


def _avg_rank_percentile(values: list[tuple[str, float]]) -> dict[str, float]:
    """Percentile (0=lowest, 1=highest) using average rank for ties, so stocks
    with an identical raw value get an identical (not arbitrarily split) score."""
    from collections import defaultdict
    groups: dict[float, list[str]] = defaultdict(list)
    for t, v in values:
        groups[v].append(t)
    n = sum(len(g) for g in groups.values())
    result: dict[str, float] = {}
    idx = 0
    for v in sorted(groups.keys()):
        tickers = groups[v]
        k = len(tickers)
        avg_rank = idx + (k - 1) / 2.0
        pct = avg_rank / max(1, n - 1)
        for t in tickers:
            result[t] = pct
        idx += k
    return result


def normalize_dispersion(stocks: list[Stock]):
    for attr in NORMALIZE_DISPERSION_FIELDS:
        pct = _avg_rank_percentile([(s.ticker, getattr(s, attr)) for s in stocks])
        for s in stocks:
            setattr(s, attr, score_from_pct(pct.get(s.ticker)))


# ─── Lynch adjustment ────────────────────────────────────────────────────────

def apply_lynch_adjustments(stocks: list[Stock]):
    for s in stocks:
        mult = 1.0
        cat = s.lynch_category

        if cat == 'Cyclical':
            cp = s.cycle_position
            if cp == 'Trough':
                mult *= 1.12
                s.flags.append('Cyclical Trough — tích lũy')
            elif cp == 'Early':
                mult *= 1.08
                s.flags.append('Cyclical Early — phục hồi')
            elif cp == 'Late':
                mult *= 0.90
                s.flags.append('Cyclical Late — giảm tỷ trọng')
            elif cp == 'Peak':
                mult *= 0.75
                s.flags.append('⚠ Cyclical Peak — bán')
            # Mid: mult = 1.0 (neutral/hold), no flag needed
            elif not cp:
                # Fallback heuristic when Cycle_Position not set
                margin_low = (s.gross_margin or 0) < 15
                cagr_negative = (s.netprofit_5y_cagr or 0) < 0
                if cagr_negative and margin_low:
                    mult *= 1.05
                    s.flags.append('Cyclical: heuristic trough (thiếu Cycle_Position)')
                margin_high = (s.gross_margin or 0) > 25
                ttm_strong = (s.netprofit_growth_ttm or 0) > 40
                low_pe = 0 < s.pe < 7
                if margin_high and ttm_strong and low_pe:
                    mult *= 0.80
                    s.flags.append('⚠ Cyclical: heuristic peak (thiếu Cycle_Position)')

        elif cat == 'Fast':
            # PEG bonus already in score; extra small boost if very high quality growth
            if (s.netprofit_5y_cagr or 0) >= 25 and (s.netprofit_growth_ttm or 0) >= 20:
                mult *= 1.08
                s.flags.append('Fast Grower with strong consistency')

        elif cat == 'Stalwart':
            # Penalty if PE >25 (overpaying for stalwart)
            if 25 < s.pe < 200:
                mult *= 0.92
                s.flags.append('Stalwart with stretched PE')

        elif cat == 'Slow':
            # Slow grower: reward solid dividend, penalize low yield
            if (s.dividend_yield or 0) >= 5:
                mult *= 1.05
            elif (s.dividend_yield or 0) < 3:
                mult *= 0.85
                s.flags.append('Slow grower with weak dividend')

        elif cat == 'Asset':
            if 0 < s.pb < 0.7:
                mult *= 1.10
                s.flags.append(f'Asset Play P/B {s.pb:.2f}')

        elif cat == 'Turnaround':
            # Reward if recent execution (TTM growth confirms recovery)
            if (s.netprofit_growth_ttm or 0) > 100:
                mult *= 1.05
                s.flags.append('Turnaround with strong recent execution')

        s.lynch_multiplier = mult


# ─── Tradability soft penalties ──────────────────────────────────────────────
# Hard universe filter (min_equity, min_volume, min_free_float) lives in
# attribute_finder/resources.py::get_company_list and is applied quarterly via
# update_companies.py — stocks below those thresholds never enter the pipeline.
#
# This stage adds *soft penalties* only: a stock that's tradeable but harder
# to enter/exit gets a multiplier on total_score and a clear warning flag.
# Tuned for ~1B VND portfolio, 1-2 year horizon — adjust thresholds if your
# portfolio size or position sizing differs.

SOFT_LIQUIDITY_TIERS = [
    (1_000_000_000, 0.92, 'Thanh khoản hạn chế (vào/ra position 100M mất nhiều ngày)'),
    (3_000_000_000, 0.97, 'Thanh khoản đủ cho position nhỏ (<50M)'),
]
SOFT_FREE_FLOAT_TIERS = [
    (5.0,  0.90, 'Free float rất thấp — DN nhà nước/holding sở hữu phần lớn'),
    (10.0, 0.95, 'Free float thấp (state-owned hoặc strategic shareholders)'),
]
SOFT_FOREIGN_ROOM_TIERS = [
    (0.001, 0.92, 'Đã kín room ngoại — không có upside từ dòng tiền nước ngoài'),
    (0.005, 0.95, 'Sắp kín room ngoại'),
]

# Defensive halt detection — if liquidity collapsed since last universe rebuild
# (e.g. mid-quarter trading halt), drop to tier X.
HALTED_LIQUIDITY_VND = 10_000_000   # < 10M VND/day strongly suggests a halt


def apply_tradability_filters(stocks: list[Stock]):
    for s in stocks:
        # ── Defensive: detect post-halt or extreme liquidity collapse ──
        if 0 < s.avg_liquidity_vnd < HALTED_LIQUIDITY_VND:
            s.flags.append(f'⚠ Có thể bị halt ({s.avg_liquidity_vnd/1e6:.1f}M VND/ngày)')
            s.tier = 'X'
            continue

        # ── Soft penalties (cascaded — only the lowest matching threshold applies) ──
        liq_mult = 1.0
        if s.avg_liquidity_vnd > 0:
            for thresh, mult, msg in SOFT_LIQUIDITY_TIERS:
                if s.avg_liquidity_vnd < thresh:
                    liq_mult = mult
                    s.flags.append(f'{msg} ({s.avg_liquidity_vnd/1e9:.1f}B/ngày)')
                    break

        ff_mult = 1.0
        if s.free_float_pct is not None:
            for thresh, mult, msg in SOFT_FREE_FLOAT_TIERS:
                if s.free_float_pct < thresh:
                    ff_mult = mult
                    s.flags.append(f'{msg} ({s.free_float_pct:.1f}%)')
                    break

        fr_mult = 1.0
        if s.foreign_room_remaining is not None and s.foreign_room_remaining > -0.5:
            for thresh, mult, msg in SOFT_FOREIGN_ROOM_TIERS:
                if s.foreign_room_remaining < thresh:
                    fr_mult = mult
                    s.flags.append(f'{msg} ({s.foreign_room_remaining*100:.2f}% còn)')
                    break

        combined = liq_mult * ff_mult * fr_mult
        if combined < 1.0:
            s.total_score = clamp(s.total_score * combined, 1.0, 10.0)
            # Re-assign tier after soft penalty
            for thresh, label in TIER_THRESHOLDS:
                if s.total_score >= thresh:
                    s.tier = label
                    break


# ─── Main scoring orchestrator ───────────────────────────────────────────────

def score_all(stocks_dict: dict[str, Stock]) -> list[Stock]:
    stocks = list(stocks_dict.values())

    score_quality(stocks)
    score_valuation(stocks)
    score_outlook(stocks)
    score_catalyst_and_risk(stocks)
    score_momentum_block(stocks)
    score_upside(stocks)
    normalize_dispersion(stocks)

    for s in stocks:
        s.base_score = sum([
            s.q_roe_s        * WEIGHTS['q_roe'],
            s.q_growth_s     * WEIGHTS['q_growth'],
            s.q_margin_s     * WEIGHTS['q_margin'],
            s.q_debt_s       * WEIGHTS['q_debt'],
            s.q_dividend_s   * WEIGHTS['q_dividend'],
            s.q_liquidity_s  * WEIGHTS['q_liquidity'],
            s.v_pe_sector_s  * WEIGHTS['v_pe_sector'],
            s.v_pe_market_s * WEIGHTS['v_pe_market'],
            s.v_pb_sector_s  * WEIGHTS['v_pb_sector'],
            s.v_pb_market_s  * WEIGHTS['v_pb_market'],
            s.v_peg_market_s * WEIGHTS['v_peg_market'],
            s.o_1y_s         * WEIGHTS['o_1y'],
            s.o_3y_s         * WEIGHTS['o_3y'],
            s.o_revision_s   * WEIGHTS['o_revision'],
            s.catalyst_s     * WEIGHTS['catalyst'],
            s.risk_s         * WEIGHTS['risk'],
            s.m_foreign_s    * WEIGHTS['m_foreign'],
            s.m_momentum_s   * WEIGHTS['m_momentum'],
            s.m_breakout_s   * WEIGHTS['m_breakout'],
            s.m_relative_s   * WEIGHTS['m_relative'],
            s.upside_s       * WEIGHTS['upside'],
        ])

    apply_lynch_adjustments(stocks)
    apply_divergence_detector(stocks)

    for s in stocks:
        s.total_score = clamp(s.base_score * s.lynch_multiplier * s.divergence_multiplier, 1.0, 10.0)
        s.score_revision = s.total_score - s.prev_total_score if s.prev_total_score > 0 else 0.0
        # Assign tier
        for thresh, label in TIER_THRESHOLDS:
            if s.total_score >= thresh:
                s.tier = label
                break

        if not s.has_qualitative:
            s.flags.append('Chưa có phân tích định tính')

    apply_tradability_filters(stocks)
    compute_alerts(stocks)

    stocks.sort(key=lambda s: s.total_score, reverse=True)
    return stocks


# ─── Output ──────────────────────────────────────────────────────────────────

def write_csv(stocks: list[Stock], path: Path):
    # User-friendly field order — flow theo cách user đọc & quyết định.
    # Quality fundamentals (ROE, CAGR, D/E) ở gần cuối vì đã được tổng hợp
    # trong scores; chỉ cần raw values khi muốn verify chi tiết.
    fields = [
        # 1. Identity
        'Ticker', 'Sector', 'Lynch', 'Cycle',
        # 2. Verdict (bottom line — kết luận cuối cùng)
        'Tier', 'Total Score', 'Score Revision',
        # 3. Price & target
        'Current Price', 'Target Price Avg', 'Upside %',
        # 4. Outlook (forward-looking)
        'Outlook 1Y', 'Outlook 3Y', 'EPS Growth %', 'Outlook Revision',
        # 5. Catalyst & Risk (forward events + meta-threats)
        'Catalyst Score', 'Catalyst Reason', 'Risk Score', 'Risk Reason',
        # 6. Valuation
        'P/E', 'P/B', 'PEG Score (Sector)', 'PEG Score (Market)',
        # 7. Story (narrative + risk alert)
        'Growth Drivers', 'Key Risks', 'Flags', 'Alert', 'Alert Reason',
        # 8. Tradability (raw values — for soft-penalty threshold tuning in Phase 3)
        'Market Cap (B VND)', 'Liquidity (B VND/day)', 'Foreign Room',
        'Free Float %', 'Gross Margin', 'Net Margin',
        # 9. Quality fundamentals (raw — để verify chi tiết)
        'ROE TTM', 'NetProfit 5Y CAGR', 'NetProfit Growth TTM', 'D/E', 'Dividend Yield',
        # 10. Score breakdown (debug — score components; sufficient to re-score with new weights)
        'Base Score', 'Lynch Mult', 'Divergence Mult',
        'O 1Y Score',  # cycle-adjusted + analyst-capped — primary outlook input for Phase 3
        'Q ROE', 'Q Growth', 'Q Margin', 'Q Debt', 'Q Liquidity',
        'V PE Sector', 'V PB', 'M Foreign', 'M Momentum', 'M Breakout', 'M Relative',
        # 11. Raw returns — for divergence/alert threshold tuning in Phase 3
        'Return 1W', 'Return 1M', 'Return 3M', 'Return 6M',
        # 12. Analyst consensus (less important — at the end)
        'Buy', 'Hold', 'Sell',
    ]
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for s in stocks:
            mc_b = s.market_cap / 1e9 if s.market_cap else 0
            liq_b = s.avg_liquidity_vnd / 1e9 if s.avg_liquidity_vnd else 0
            # Numeric values only (no %, no +, no thousand separators) so Excel/Sheets sort numerically.
            fr = f'{s.foreign_room_remaining*100:.2f}' if s.foreign_room_remaining is not None else ''
            upside = ''
            if s.target_price_avg > 0 and s.current_price > 0:
                upside = f'{(s.target_price_avg/s.current_price - 1)*100:.2f}'
            w.writerow({
                # 1. Identity
                'Ticker':              s.ticker,
                'Sector':              s.sector or s.sector_vi or '',
                'Lynch':               s.lynch_category + ('*' if s.lynch_overridden else ''),
                'Cycle':               s.cycle_position or '',
                # 2. Verdict
                'Tier':                s.tier,
                'Total Score':         f'{s.total_score:.2f}',
                'Alert':               s.alert,
                'Alert Reason':        s.alert_reason,
                'Score Revision':      f'{s.score_revision:.2f}' if s.score_revision else '0',
                # 3. Price & Consensus
                'Current Price':       f'{s.current_price:.0f}',
                'Target Price Avg':    f'{s.target_price_avg:.0f}' if s.target_price_avg else '',
                'Upside %':            upside,
                'Buy':                 s.buy_count,
                'Hold':                s.hold_count,
                'Sell':                s.sell_count,
                # 4. Outlook
                'Outlook 1Y':          s.outlook_1y or '',
                'Outlook 3Y':          s.outlook_3y or '',
                'EPS Growth %':        f'{s.eps_growth_forecast_pct:.1f}' if s.eps_growth_forecast_pct is not None else '',
                'Outlook Revision':    f'{s.outlook_revision}' if s.outlook_revision else '',
                # 5. Catalyst & Risk
                'Catalyst Score':      f'{s.catalyst_score:.0f}' if s.catalyst_score is not None else '',
                'Catalyst Reason':     s.catalyst_reason,
                'Risk Score':          f'{s.structural_risk_score:.0f}' if s.structural_risk_score is not None else '',
                'Risk Reason':         s.structural_risk_reason,
                # 6. Quality fundamentals
                'ROE TTM':             f'{s.roe:.1f}' if s.roe is not None else '',
                'NetProfit 5Y CAGR':   f'{s.netprofit_5y_cagr:.1f}' if s.netprofit_5y_cagr is not None else '',
                'NetProfit Growth TTM':f'{s.netprofit_growth_ttm:.1f}' if s.netprofit_growth_ttm is not None else '',
                'D/E':                 f'{s.debt_to_equity:.1f}' if s.debt_to_equity is not None else ('bank' if s.is_bank else ''),
                'Dividend Yield':      f'{s.dividend_yield:.1f}' if s.dividend_yield is not None else '',
                # 7. Valuation
                'P/E':                 f'{s.pe:.1f}',
                'P/B':                 f'{s.pb:.2f}',
                'PEG Score (Sector)':  f'{s.v_peg_sector_s:.1f}',
                'PEG Score (Market)':  f'{s.v_peg_market_s:.1f}',
                # 8. Story
                'Growth Drivers':      s.growth_drivers,
                'Key Risks':           s.key_risks,
                'Flags':               '; '.join(s.flags) if s.flags else '',
                # 9. Tradability
                'Market Cap (B VND)':  f'{mc_b:.0f}',
                'Liquidity (B VND/day)':f'{liq_b:.1f}',
                'Foreign Room':        fr,
                'Free Float %':        f'{s.free_float_pct:.1f}' if s.free_float_pct is not None else '',
                'Gross Margin':        f'{s.gross_margin:.1f}' if s.gross_margin is not None else '',
                'Net Margin':          f'{s.net_margin:.1f}' if s.net_margin is not None else '',
                # 10. Score breakdown
                'Base Score':          f'{s.base_score:.2f}',
                'Lynch Mult':          f'{s.lynch_multiplier:.2f}',
                'Divergence Mult':     f'{s.divergence_multiplier:.2f}',
                'O 1Y Score':          f'{s.o_1y_s:.2f}',
                'Q ROE':               f'{s.q_roe_s:.1f}',
                'Q Growth':            f'{s.q_growth_s:.1f}',
                'Q Margin':            f'{s.q_margin_s:.1f}',
                'Q Debt':              f'{s.q_debt_s:.1f}',
                'Q Liquidity':         f'{s.q_liquidity_s:.1f}',
                'V PE Sector':         f'{s.v_pe_sector_s:.1f}',
                'V PB':                f'{s.v_pb_sector_s:.1f}',
                'M Foreign':           f'{s.m_foreign_s:.1f}',
                'M Momentum':          f'{s.m_momentum_s:.1f}',
                'M Breakout':          f'{s.m_breakout_s:.1f}',
                'M Relative':          f'{s.m_relative_s:.1f}',
                # 11. Raw returns
                'Return 1W':           f'{s.return_1w:.4f}',
                'Return 1M':           f'{s.return_1m:.4f}',
                'Return 3M':           f'{s.return_3m:.4f}',
                'Return 6M':           f'{s.return_6m:.4f}',
            })


def write_markdown(stocks: list[Stock], path: Path):
    today = date.today().strftime('%d/%m/%Y')
    total = len(stocks)
    qual_count = sum(1 for s in stocks if s.has_qualitative)

    tier_groups: dict[str, list[Stock]] = {t: [] for t in 'SABCDX'}
    lynch_groups: dict[str, list[Stock]] = {}
    sector_groups: dict[str, list[Stock]] = {}
    for s in stocks:
        tier_groups[s.tier].append(s)
        lynch_groups.setdefault(s.lynch_category, []).append(s)
        # Display in VI; grouping key uses VI to avoid splitting same logical sector
        sec = sector_vi(s.sector) if s.sector else (s.sector_vi or 'Chưa phân loại')
        sector_groups.setdefault(sec, []).append(s)

    L = []
    w = L.append

    w(f'# Báo Cáo Phân Tích & Xếp Hạng Cổ Phiếu Việt Nam (v2)')
    w('')
    w(f'**Ngày:** {today}  |  **Tổng:** {total} mã  |  **Có định tính:** {qual_count}')
    w('')
    w('**Lưu ý:** Không khuyến nghị mua/bán. Chỉ là công cụ sàng lọc.')
    w('')
    w('---')
    w('')

    # 1. Methodology
    w('## 1. Phương pháp')
    w('')
    w('| Nhóm | Trọng số | Tiêu chí |')
    w('|------|----------|----------|')
    w(f"| **Quality** | 25% | ROE, Growth (5Y CAGR + TTM), Margin, D/E, DivYield, Liquidity |")
    w(f"| **Valuation** | 18% | P/E vs ngành ({WEIGHTS['v_pe_sector']*100:.0f}%), P/E toàn thị trường ({WEIGHTS['v_pe_market']*100:.0f}%), P/B vs ngành ({WEIGHTS['v_pb_sector']*100:.0f}%), P/B toàn thị trường ({WEIGHTS['v_pb_market']*100:.0f}%), PEG toàn thị trường ({WEIGHTS['v_peg_market']*100:.0f}%; PEG theo ngành hiển thị trong CSV để tham khảo nhưng không tính vào base score) |")
    w(f"| **Outlook** | 35% | TV1Y ({WEIGHTS['o_1y']*100:.0f}%) + TV3Y ({WEIGHTS['o_3y']*100:.0f}%) + Revision tuần ({WEIGHTS['o_revision']*100:.0f}%) |")
    w(f"| **Cash flow & Momentum** | 15% | Foreign room ({WEIGHTS['m_foreign']*100:.0f}%) + Momentum ({WEIGHTS['m_momentum']*100:.0f}%) + Breakout ({WEIGHTS['m_breakout']*100:.0f}%) |")
    w(f"| **Upside** | 5% | Giá vs target consensus CTCK |")
    w('')
    w('**Lynch adjustment** (multiplicative trên base score):')
    w('')
    w('- Cyclical: ×1.10 nếu near trough (margin thấp + growth âm), ×0.75 nếu near peak (margin cao + PE thấp + growth mạnh)')
    w('- Fast Grower: ×1.08 nếu 5Y CAGR ≥25% và TTM ≥20%')
    w('- Stalwart: ×0.92 nếu PE >25 (overpaying)')
    w('- Slow Grower: ×1.05 nếu DivYield ≥5%, ×0.85 nếu DivYield <3%')
    w('- Asset Play: ×1.10 nếu P/B <0.7')
    w('- Turnaround: ×1.05 nếu TTM growth >100%')
    w('')
    w('**Universe filter (quarterly, tuned cho ~1B VND, horizon 1-2 năm):**')
    w('')
    w('Áp dụng tại `update_companies.py` — mã không đủ điều kiện không vào pipeline:')
    w('')
    w('- Book equity < 1.000 tỷ VND (loại micro-caps)')
    w('- Avg trading value < 100M VND/ngày (không thể vào/ra position 50M)')
    w('- Free float < 2% (locked-up state-owned)')
    w('')
    w('**Soft penalty trên total_score** (mã ở universe nhưng khó giao dịch):')
    w('')
    w('- liquidity <1B → ×0.92, 1B-3B → ×0.97')
    w('- free float <5% → ×0.90, 5-10% → ×0.95')
    w('- foreign room <0.1% → ×0.92, <0.5% → ×0.95')
    w('- Tier X (defensive): liquidity <10M → có thể bị halt')
    w('')
    w('### Xếp hạng Tier')
    w('')
    w('| Tier | Điểm | Ý nghĩa |')
    w('|------|------|---------|')
    w('| **S** | ≥ 8.0 | Hấp dẫn nhất |')
    w('| **A** | 7.0–7.9 | Tốt |')
    w('| **B** | 6.0–6.9 | Trung bình khá |')
    w('| **C** | 5.0–5.9 | Trung bình |')
    w('| **D** | < 5.0 | Kém hấp dẫn |')
    w('| **X** | filter | Loại do thanh khoản/free float |')
    w('')
    w('---')
    w('')

    # 2. Top 20
    w('## 2. Top 20 cổ phiếu')
    w('')
    w('| # | Mã | Ngành | Lynch | Tier | Tổng | Δ tuần | TV1Y | ROE | Growth TTM | P/E | Giá | KL/ngày |')
    w('|---|-----|-------|-------|------|------|--------|------|-----|-----------|-----|-----|---------|')
    rankable = [s for s in stocks if s.tier != 'X']
    for i, s in enumerate(rankable[:20], 1):
        sec = sector_vi(s.sector)[:12] if s.sector else '—'
        rev = f'{s.score_revision:+.2f}' if s.score_revision else '—'
        roe = f'{s.roe:.0f}%' if s.roe is not None else '—'
        gr = f'{s.netprofit_growth_ttm:+.0f}%' if s.netprofit_growth_ttm is not None else '—'
        liq_b = s.avg_liquidity_vnd / 1e9 if s.avg_liquidity_vnd else 0
        p = f"{int(s.current_price):,}".replace(',', '.')
        w(f"| {i} | **{s.ticker}** | {sec} | {s.lynch_category[:5]} | {s.tier} | **{s.total_score:.2f}** "
          f"| {rev} | {s.outlook_1y or '—'} | {roe} | {gr} | {s.pe:.1f} | {p} | {liq_b:.1f}B |")
    w('')
    w('---')
    w('')

    # 3. Top 10 detailed
    w('## 3. Phân tích chi tiết Top 10')
    w('')
    for i, s in enumerate(rankable[:10], 1):
        p = f"{int(s.current_price):,}".replace(',', '.')
        w(f'### {i}. {s.ticker} — {sector_vi(s.sector)}')
        w('')
        w(f'**Tier {s.tier}** — Tổng điểm **{s.total_score:.2f}/10** (base {s.base_score:.2f} × Lynch {s.lynch_multiplier:.2f})')
        w(f'**Lynch Category:** {s.lynch_category} — {s.lynch_reason}')
        w('')
        w('| Chỉ tiêu | Giá trị |')
        w('|----------|---------|')
        w(f'| Giá / Vốn hóa | {p} VND / {s.market_cap/1e9:,.0f}B VND |')
        w(f'| P/E / P/B / EV/EBITDA | {s.pe:.1f}x / {s.pb:.2f} / {(f"{s.ev_ebitda:.1f}x" if s.ev_ebitda else "—")} |')
        w(f'| ROE / ROA | {(f"{s.roe:.1f}%" if s.roe is not None else "—")} / {(f"{s.roa:.1f}%" if s.roa is not None else "—")} |')
        w(f'| Growth TTM (DT/LN) | {(f"{s.revenue_growth_ttm:+.1f}%" if s.revenue_growth_ttm else "—")} / {(f"{s.netprofit_growth_ttm:+.1f}%" if s.netprofit_growth_ttm else "—")} |')
        w(f'| 5Y CAGR (DT/LN) | {(f"{s.revenue_5y_cagr:+.1f}%" if s.revenue_5y_cagr else "—")} / {(f"{s.netprofit_5y_cagr:+.1f}%" if s.netprofit_5y_cagr else "—")} |')
        w(f'| Margin (Gross/Net) | {(f"{s.gross_margin:.1f}%" if s.gross_margin else "—")} / {(f"{s.net_margin:.1f}%" if s.net_margin else "—")} |')
        w(f'| D/E | {(f"{s.debt_to_equity:.1f}%" if s.debt_to_equity is not None else "n/a (bank)" if s.is_bank else "—")} |')
        w(f'| Dividend Yield | {(f"{s.dividend_yield:.2f}%" if s.dividend_yield is not None else "—")} |')
        w(f'| Foreign Room còn | {(f"{s.foreign_room_remaining*100:.1f}%" if s.foreign_room_remaining is not None else "—")} ({(f"{s.foreign_pct*100:.1f}%" if s.foreign_pct else "—")} / max {(f"{s.foreign_max_pct*100:.0f}%" if s.foreign_max_pct else "—")}) |')
        w(f'| Thanh khoản TB 1M | {s.avg_liquidity_vnd/1e9:,.1f} tỷ/ngày |')
        w(f'| Khuyến nghị CTCK | **Mua {s.buy_count}** / Giữ {s.hold_count} / Bán {s.sell_count} (Target: {s.target_price_avg:,.0f}) |')
        w(f'| Triển vọng 1Y / 3Y | **{s.outlook_1y or "—"}** / **{s.outlook_3y or "—"}**' + (f' (Δ {s.outlook_revision:+d} so với tuần trước)' if s.outlook_revision else '') + ' |')
        w('')
        if s.growth_drivers:
            w(f'**Động lực:** {s.growth_drivers}')
            w('')
        if s.key_risks:
            w(f'**Rủi ro:** {s.key_risks}')
            w('')
        if s.flags:
            w(f'**Cảnh báo:** {"; ".join(s.flags)}')
            w('')
        w('---')
        w('')

    # 4. Lynch breakdown
    w('## 4. Phân nhóm theo Peter Lynch Category')
    w('')
    lynch_labels = {
        'Fast': '🚀 Fast Growers (EPS 5Y CAGR ≥20%)',
        'Stalwart': '🏛️ Stalwarts (8-15% growth, large cap, ROE>12%)',
        'Slow': '🐢 Slow Growers (cổ tức là chính)',
        'Cyclical': '🔄 Cyclicals (theo chu kỳ ngành)',
        'Turnaround': '🩹 Turnarounds (TTM growth >100% từ đáy)',
        'Asset': '💎 Asset Plays (P/B <0.9, tiềm năng tài sản ẩn)',
        'Unknown': '❓ Unknown (không đủ dữ liệu)',
    }
    for cat in ['Fast', 'Stalwart', 'Slow', 'Cyclical', 'Turnaround', 'Asset', 'Unknown']:
        group = lynch_groups.get(cat, [])
        if not group:
            continue
        group_sorted = sorted(group, key=lambda x: x.total_score, reverse=True)
        w(f'### {lynch_labels[cat]} — {len(group)} mã')
        w('')
        if cat == 'Cyclical':
            w('| Mã | Ngành | Tier | Điểm | Margin | Growth TTM | 5Y CAGR | P/E | Vị trí chu kỳ |')
            w('|-----|-------|------|------|--------|-----------|---------|-----|----------------|')
            for s in group_sorted[:25]:
                pos = '⚠ Peak?' if any('peak' in fl.lower() for fl in s.flags) else ('Trough?' if any('trough' in fl.lower() for fl in s.flags) else 'Mid')
                w(f'| **{s.ticker}** | {sector_vi(s.sector)[:14]} | {s.tier} | {s.total_score:.2f} '
                  f'| {(f"{s.gross_margin:.1f}%" if s.gross_margin else "—")} '
                  f'| {(f"{s.netprofit_growth_ttm:+.0f}%" if s.netprofit_growth_ttm is not None else "—")} '
                  f'| {(f"{s.netprofit_5y_cagr:+.1f}%" if s.netprofit_5y_cagr is not None else "—")} '
                  f'| {s.pe:.1f} | {pos} |')
        else:
            w('| Mã | Ngành | Tier | Điểm | TV1Y | ROE | Growth TTM | P/E | DivYield |')
            w('|-----|-------|------|------|------|-----|-----------|-----|----------|')
            for s in group_sorted[:25]:
                w(f'| **{s.ticker}** | {sector_vi(s.sector)[:14]} | {s.tier} | {s.total_score:.2f} '
                  f'| {s.outlook_1y or "—"} '
                  f'| {(f"{s.roe:.0f}%" if s.roe is not None else "—")} '
                  f'| {(f"{s.netprofit_growth_ttm:+.0f}%" if s.netprofit_growth_ttm is not None else "—")} '
                  f'| {s.pe:.1f} '
                  f'| {(f"{s.dividend_yield:.1f}%" if s.dividend_yield else "—")} |')
        w('')
    w('---')
    w('')

    # 5. Tier breakdown
    w('## 5. Phân nhóm theo Tier')
    w('')
    tier_labels = {
        'S': 'Tier S — Hấp dẫn nhất',
        'A': 'Tier A — Tốt',
        'B': 'Tier B — Trung bình khá',
        'C': 'Tier C — Trung bình',
        'D': 'Tier D — Kém hấp dẫn',
        'X': 'Tier X — Loại (thanh khoản/free float)',
    }
    for t in 'SABCDX':
        group = tier_groups[t]
        w(f'### {tier_labels[t]} ({len(group)} mã)')
        w('')
        if not group:
            w('*Không có.*')
        else:
            w(', '.join(f'**{s.ticker}**' for s in sorted(group, key=lambda x: x.total_score, reverse=True)))
        w('')

    w('---')
    w('')

    # 6. Sector analysis
    w('## 6. Phân tích theo ngành')
    w('')
    sorted_sectors = sorted(sector_groups.items(),
                            key=lambda x: max(s.total_score for s in x[1]),
                            reverse=True)
    for sec_name, sec_stocks in sorted_sectors:
        if len(sec_stocks) < 2:
            continue
        sec_sorted = sorted(sec_stocks, key=lambda x: x.total_score, reverse=True)
        avg_sc = sum(s.total_score for s in sec_stocks) / len(sec_stocks)
        avg_pe = sum(s.pe for s in sec_stocks if 0 < s.pe < 200) / max(1, sum(1 for s in sec_stocks if 0 < s.pe < 200))
        w(f'### {sec_name} ({len(sec_stocks)} mã | điểm TB: {avg_sc:.2f} | P/E TB: {avg_pe:.1f})')
        w('')
        w('| Mã | Lynch | Tier | Điểm | TV1Y | ROE | P/E | Giá |')
        w('|-----|-------|------|------|------|-----|-----|------|')
        for s in sec_sorted[:15]:
            p = f"{int(s.current_price):,}".replace(',', '.')
            w(f'| {s.ticker} | {s.lynch_category[:5]} | {s.tier} | {s.total_score:.2f} '
              f'| {s.outlook_1y or "—"} '
              f'| {(f"{s.roe:.0f}%" if s.roe is not None else "—")} '
              f'| {s.pe:.1f} | {p} |')
        w('')
    w('---')
    w('')

    # 7. Revision watchlist (week-over-week movers)
    movers_up = sorted([s for s in stocks if s.score_revision > 0.3 and s.tier != 'X'],
                       key=lambda x: x.score_revision, reverse=True)[:15]
    movers_down = sorted([s for s in stocks if s.score_revision < -0.3 and s.tier != 'X'],
                         key=lambda x: x.score_revision)[:15]
    if movers_up or movers_down:
        w('## 7. Biến động tuần (Score Revision)')
        w('')
        if movers_up:
            w('### 📈 Tăng điểm mạnh nhất')
            w('')
            w('| Mã | Tier | Tổng | Δ tuần | Lý do chính |')
            w('|-----|------|------|--------|-------------|')
            for s in movers_up:
                reason = []
                if s.outlook_revision > 0:
                    reason.append(f'TV1Y +{s.outlook_revision}')
                if s.tier != s.prev_tier and s.prev_tier:
                    reason.append(f'{s.prev_tier}→{s.tier}')
                w(f'| **{s.ticker}** | {s.tier} | {s.total_score:.2f} | **+{s.score_revision:.2f}** | {", ".join(reason) or "—"} |')
            w('')
        if movers_down:
            w('### 📉 Giảm điểm mạnh nhất')
            w('')
            w('| Mã | Tier | Tổng | Δ tuần | Lý do chính |')
            w('|-----|------|------|--------|-------------|')
            for s in movers_down:
                reason = []
                if s.outlook_revision < 0:
                    reason.append(f'TV1Y {s.outlook_revision}')
                if s.tier != s.prev_tier and s.prev_tier:
                    reason.append(f'{s.prev_tier}→{s.tier}')
                w(f'| {s.ticker} | {s.tier} | {s.total_score:.2f} | **{s.score_revision:.2f}** | {", ".join(reason) or "—"} |')
            w('')
        w('---')
        w('')

    # 8. Stats
    w('## 8. Thống kê')
    w('')
    valid_pe = [s for s in stocks if 0 < s.pe < 200]
    median_pe = sorted(s.pe for s in valid_pe)[len(valid_pe) // 2] if valid_pe else 0
    w('| Chỉ tiêu | Giá trị |')
    w('|----------|---------|')
    w(f'| Tổng số CK | {total} |')
    w(f'| Có định tính | {qual_count} |')
    for t in 'SABCDX':
        w(f'| Tier {t} | {len(tier_groups[t])} |')
    w(f'| P/E trung vị | {median_pe:.1f}x |')
    w(f'| Có upside >20% | {sum(1 for s in stocks if s.predict_upside > 0.20)} |')
    w(f'| Foreign room <5% | {sum(1 for s in stocks if (s.foreign_room_remaining or 1) < 0.05)} |')
    w(f'| Liquidity >5B/ngày | {sum(1 for s in stocks if s.avg_liquidity_vnd > 5e9)} |')
    w('')
    w('---')
    w('')
    w(f'*Báo cáo tự động — {today}*')

    with open(path, 'w') as f:
        f.write('\n'.join(L))


# ─── Main ────────────────────────────────────────────────────────────────────

def main():
    print(f'📖 Loading {QUANT_PATH.name}')
    stocks = load_quantitative(QUANT_PATH)
    print(f'   → {len(stocks)} stocks')

    print(f'📖 Loading {FUND_PATH.name}')
    merge_fundamentals(stocks, FUND_PATH)

    # ⚠ Order matters: load rule-based Lynch FIRST as baseline,
    # then qualitative LAST so Lynch_Override (AI work) wins.
    print(f'📖 Loading {LYNCH_PATH.name} (rule-based baseline)')
    merge_lynch(stocks, LYNCH_PATH)

    print(f'📖 Loading {QUAL_PATH.name} (AI overrides)')
    merge_qualitative(stocks, QUAL_PATH)

    print(f'📖 Loading previous snapshot (if any)')
    merge_previous_snapshot(stocks)

    print('📈 Applying smoothed growth (CafeF+KBS history, replaces vendor 5Y CAGR/TTM where computable)')
    apply_smoothed_growth(stocks)

    print('📊 Scoring...')
    ranked = score_all(stocks)

    print('💾 Writing CSV')
    write_csv(ranked, CSV_OUT)

    # Save snapshot for week-over-week revision tracking next run.
    # Same-week reruns overwrite (last run = baseline for next week).
    iso_year, iso_week, _ = date.today().isocalendar()
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    snapshot_path = SNAPSHOT_DIR / f'{iso_year}-W{iso_week:02d}.csv'
    shutil.copy(CSV_OUT, snapshot_path)
    # Prune snapshots older than 52 weeks
    snaps = sorted(SNAPSHOT_DIR.glob('*.csv'))
    if len(snaps) > 52:
        for old in snaps[:-52]:
            old.unlink()
    print(f'📸 Snapshot: {snapshot_path.name}')

    print('📝 Writing Markdown')
    MD_OUT.parent.mkdir(parents=True, exist_ok=True)
    write_markdown(ranked, MD_OUT)

    tier_count = {t: 0 for t in 'SABCDX'}
    for s in ranked:
        tier_count[s.tier] += 1
    print(f'\n✅ Tiers: ' + ' '.join(f'{t}={c}' for t, c in tier_count.items()))
    print('Top 10:')
    rankable = [s for s in ranked if s.tier != 'X']
    for i, s in enumerate(rankable[:10], 1):
        rev = f' Δ{s.score_revision:+.2f}' if s.score_revision else ''
        print(f'  {i:2d}. {s.ticker:<5} [{s.lynch_category[:5]:<5}] {s.tier} {s.total_score:.2f}{rev}  ({s.sector[:15]})')

    # Stop-loss alerts: liệt kê mọi mã có alert (đặc biệt là mã user đang nắm)
    alerts = [s for s in ranked if s.alert]
    if alerts:
        stop_loss = [s for s in alerts if s.alert == 'STOP LOSS']
        watch = [s for s in alerts if s.alert == 'WATCH']
        print(f'\n🚨 Cảnh báo nguy hiểm — không ảnh hưởng score nhưng cần chú ý:')
        if stop_loss:
            print(f'  STOP LOSS ({len(stop_loss)} mã):')
            for s in stop_loss[:10]:
                print(f'    • {s.ticker:<5} [{s.tier}] {s.alert_reason}')
        if watch:
            print(f'  WATCH ({len(watch)} mã):')
            for s in watch[:10]:
                print(f'    • {s.ticker:<5} [{s.tier}] {s.alert_reason}')

    # Sector concentration check: nếu S+A có ≥4 mã cùng sector → warn
    # VN có vài đợt sector-wide crash (BĐS Q3/24, cao su Q1/25, thép Q3/23) — concentration risk thực sự
    top_picks = [s for s in ranked if s.tier in ('S', 'A')]
    if top_picks:
        sec_groups: dict[str, list] = {}
        for s in top_picks:
            sec = sector_vi(s.sector) if s.sector else 'Chưa phân loại'
            sec_groups.setdefault(sec, []).append(s.ticker)
        crowded = {sec: tickers for sec, tickers in sec_groups.items() if len(tickers) >= 4}
        if crowded:
            print(f'\n⚠️  Sector concentration warning (S+A picks):')
            for sec, tickers in sorted(crowded.items(), key=lambda x: -len(x[1])):
                print(f'   • {sec}: {len(tickers)} mã ({", ".join(tickers)})')
            print('   → Cân nhắc giảm exposure 1 sector hoặc thêm mã defensive khác sector')


if __name__ == '__main__':
    main()
