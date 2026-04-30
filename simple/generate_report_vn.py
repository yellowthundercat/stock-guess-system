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
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

_BASE = Path(__file__).resolve().parent.parent

QUANT_PATH    = _BASE / 'data' / 'companies_insight.csv'
FUND_PATH     = _BASE / 'data' / 'companies_fundamental.csv'
QUAL_PATH     = _BASE / 'data' / 'companies_qualitative.csv'
LYNCH_PATH    = _BASE / 'data' / 'companies_lynch.csv'
SNAPSHOT_DIR  = _BASE / 'data' / 'snapshots'
CSV_OUT       = _BASE / 'data' / 'stock_analysis_output_vn.csv'
MD_OUT        = Path(__file__).resolve().parent / 'docs' / 'stock_analysis_report_vn.md'


# ─── Weights ─────────────────────────────────────────────────────────────────
WEIGHTS = {
    # Quality (25%)
    'q_roe':          0.07,
    'q_growth':       0.07,
    'q_margin':       0.04,
    'q_debt':         0.03,
    'q_dividend':     0.02,
    'q_liquidity':    0.02,
    # Valuation (20%)
    'v_pe_sector':    0.08,
    'v_pe_history':   0.05,
    'v_pb':           0.04,
    'v_peg':          0.03,
    # Outlook (35%)
    'o_1y':           0.20,
    'o_3y':           0.10,
    'o_revision':     0.05,
    # Cash flow / Momentum (15%)
    'm_foreign':      0.05,
    'm_momentum':     0.07,
    'm_breakout':     0.03,
    # Upside (5%)
    'upside':         0.05,
}
assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-6, f'Weights sum != 1.0: {sum(WEIGHTS.values())}'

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
    is_breakout: bool = False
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
    # Lynch
    lynch_category: str = 'Unknown'
    lynch_reason: str = ''
    lynch_overridden: bool = False  # True if AI overrode rule-based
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
    v_pe_history_s: float = 5.0
    v_pb_s: float = 5.0
    v_peg_s: float = 5.0
    o_1y_s: float = 5.0
    o_3y_s: float = 5.0
    o_revision_s: float = 5.0
    m_foreign_s: float = 5.0
    m_momentum_s: float = 5.0
    m_breakout_s: float = 5.0
    upside_s: float = 5.0
    # final
    base_score: float = 0.0
    lynch_multiplier: float = 1.0
    total_score: float = 0.0
    tier: str = 'D'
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
            s.is_breakout = str(row.get('Breakout', '')).strip().lower() == 'true'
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
                s.lynch_reason = (s.lynch_reason + f' | Cycle: {cycle}').strip(' |')
            eps_fc = _f(row.get('EPS_Forecast_2026'))
            if eps_fc:
                # Use as forward EPS for refined PEG / upside if needed
                pass
            s.has_qualitative = bool(s.outlook_1y or s.outlook_3y)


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


# ─── Scoring helpers ─────────────────────────────────────────────────────────

def percentile_map(values: list[tuple[str, float]], lower_is_better: bool = False) -> dict[str, float]:
    """Return ticker → percentile (0-1, higher=better)."""
    valid = [(t, v) for t, v in values if v is not None]
    if not valid:
        return {}
    valid.sort(key=lambda x: x[1], reverse=lower_is_better)
    n = len(valid)
    return {t: (n - 1 - rank) / max(1, n - 1) for rank, (t, _) in enumerate(valid)}


def score_from_pct(pct: float | None) -> float:
    if pct is None:
        return 5.0
    return clamp(1.0 + pct * 9.0)


# ─── Quality scoring ─────────────────────────────────────────────────────────

def score_quality(stocks: list[Stock]):
    """
    Score quality on 6 dimensions. Each dim returns 1-10.
    """
    # ROE percentile (higher = better)
    roe_pct = percentile_map([(s.ticker, s.roe) for s in stocks])
    # Growth: blend 5Y CAGR (60%) + TTM (40%) with sane bounds
    growth_score = {}
    for s in stocks:
        g5 = s.netprofit_5y_cagr if s.netprofit_5y_cagr is not None else None
        gt = s.netprofit_growth_ttm if s.netprofit_growth_ttm is not None else None
        if g5 is None and gt is None:
            growth_score[s.ticker] = 5.0
            continue
        # Normalize to 1-10: 0%→3, 15%→7, 30%+→9, >50%→10. Negative:<3.
        def norm(g):
            if g is None:
                return None
            if g <= -30: return 1.0
            if g < 0:    return 1.0 + (g + 30) / 30 * 2.0          # 1→3
            if g < 15:   return 3.0 + g / 15 * 4.0                  # 3→7
            if g < 30:   return 7.0 + (g - 15) / 15 * 2.0           # 7→9
            if g < 50:   return 9.0 + (g - 30) / 20 * 1.0           # 9→10
            return 10.0
        s5 = norm(g5)
        st = norm(gt)
        if s5 is None:
            growth_score[s.ticker] = st
        elif st is None:
            growth_score[s.ticker] = s5
        else:
            growth_score[s.ticker] = s5 * 0.6 + st * 0.4

    # Margin score: net margin percentile within sector if possible, else cross-sectional
    margin_pct = percentile_map([(s.ticker, s.net_margin) for s in stocks])

    # Debt: lower is better; banks excluded (set neutral 5)
    de_pct_input = [(s.ticker, s.debt_to_equity) for s in stocks if not s.is_bank and s.debt_to_equity is not None]
    de_pct = percentile_map(de_pct_input, lower_is_better=True)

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

    # P/E vs cross-sectional (used as proxy for "vs history" since we don't have time series yet)
    cross_pe_pct = percentile_map([(s.ticker, s.pe) for s in stocks if 0 < s.pe < 200], lower_is_better=True)

    # PEG = P/E / growth (only for Fast/Stalwart-style companies with positive earnings & growth)
    for s in stocks:
        if 0 < s.pe < 200 and s.netprofit_growth_ttm and s.netprofit_growth_ttm > 5:
            peg = s.pe / s.netprofit_growth_ttm
            # PEG <0.5 = great (10), 1 = fair (7), 1.5 = expensive (4), >2 = bad (1)
            if peg < 0.5: peg_s = 10.0
            elif peg < 1.0: peg_s = 7.0 + (1.0 - peg) * 6.0    # 1.0→7, 0.5→10
            elif peg < 1.5: peg_s = 4.0 + (1.5 - peg) * 6.0    # 1.5→4, 1.0→7
            elif peg < 2.0: peg_s = 1.0 + (2.0 - peg) * 6.0    # 2.0→1, 1.5→4
            else: peg_s = 1.0
            s.v_peg_s = clamp(peg_s)
        else:
            s.v_peg_s = 5.0

        # Penalize negative P/E (loss-making) heavily
        if s.pe <= 0:
            s.v_pe_sector_s = 1.0
            s.v_pe_history_s = 1.0
            s.flags.append('PE âm (lỗ)')
        elif s.pe > 200:
            s.v_pe_sector_s = 1.5
            s.v_pe_history_s = 1.5
            s.flags.append('PE cực cao (>200)')
        else:
            s.v_pe_sector_s = score_from_pct(sector_pe_pct.get(s.ticker))
            s.v_pe_history_s = score_from_pct(cross_pe_pct.get(s.ticker))

        if s.pb <= 0:
            s.v_pb_s = 3.0
        else:
            s.v_pb_s = score_from_pct(sector_pb_pct.get(s.ticker))


# ─── Outlook scoring ─────────────────────────────────────────────────────────

def score_outlook(stocks: list[Stock]):
    for s in stocks:
        s.o_1y_s = clamp(float(s.outlook_1y)) if s.outlook_1y > 0 else 5.0
        s.o_3y_s = clamp(float(s.outlook_3y)) if s.outlook_3y > 0 else 5.0
        # Revision: prior outlook vs current
        if s.prev_outlook_1y > 0 and s.outlook_1y > 0:
            s.outlook_revision = s.outlook_1y - s.prev_outlook_1y
            # +2 = very positive, 0 = neutral, -2 = bad. Map to 1-10 with neutral=5.
            s.o_revision_s = clamp(5.0 + s.outlook_revision * 1.5)
        elif s.prev_total_score > 0:
            # Use total score change as proxy
            delta = s.total_score - s.prev_total_score  # may be 0 here, set later
            s.score_revision = delta
            s.o_revision_s = 5.0  # placeholder; recompute below
        else:
            s.o_revision_s = 5.0  # no history yet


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

        # Breakout: bonus if recent + healthy volume
        if s.is_breakout:
            s.m_breakout_s = 8.0 + min(2.0, (s.volume_ratio - 1.5))
            s.flags.append(f'Breakout ({s.consolidation_days}d, vol {s.volume_ratio:.1f}x)')
        else:
            s.m_breakout_s = 5.0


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


# ─── Lynch adjustment ────────────────────────────────────────────────────────

def apply_lynch_adjustments(stocks: list[Stock]):
    for s in stocks:
        mult = 1.0
        cat = s.lynch_category

        if cat == 'Cyclical':
            # Margin trend & growth signal where in cycle
            margin_low = (s.gross_margin or 0) < 15
            ttm_negative = (s.netprofit_growth_ttm or 0) < -20
            cagr_negative = (s.netprofit_5y_cagr or 0) < 0
            # Trough signs: bad recent earnings + low margin → likely near bottom
            if (ttm_negative or cagr_negative) and margin_low:
                mult *= 1.10
                s.flags.append('Cyclical near trough — margin/growth depressed')
            # Peak signs: very high margin + strong recent profits + low PE
            margin_high = (s.gross_margin or 0) > 25
            ttm_strong = (s.netprofit_growth_ttm or 0) > 40
            low_pe = 0 < s.pe < 7
            if margin_high and ttm_strong and low_pe:
                mult *= 0.75
                s.flags.append('⚠ Cyclical near peak — margin/PE/growth all elevated')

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
    score_momentum_block(stocks)
    score_upside(stocks)

    for s in stocks:
        s.base_score = sum([
            s.q_roe_s        * WEIGHTS['q_roe'],
            s.q_growth_s     * WEIGHTS['q_growth'],
            s.q_margin_s     * WEIGHTS['q_margin'],
            s.q_debt_s       * WEIGHTS['q_debt'],
            s.q_dividend_s   * WEIGHTS['q_dividend'],
            s.q_liquidity_s  * WEIGHTS['q_liquidity'],
            s.v_pe_sector_s  * WEIGHTS['v_pe_sector'],
            s.v_pe_history_s * WEIGHTS['v_pe_history'],
            s.v_pb_s         * WEIGHTS['v_pb'],
            s.v_peg_s        * WEIGHTS['v_peg'],
            s.o_1y_s         * WEIGHTS['o_1y'],
            s.o_3y_s         * WEIGHTS['o_3y'],
            s.o_revision_s   * WEIGHTS['o_revision'],
            s.m_foreign_s    * WEIGHTS['m_foreign'],
            s.m_momentum_s   * WEIGHTS['m_momentum'],
            s.m_breakout_s   * WEIGHTS['m_breakout'],
            s.upside_s       * WEIGHTS['upside'],
        ])

    apply_lynch_adjustments(stocks)

    for s in stocks:
        s.total_score = clamp(s.base_score * s.lynch_multiplier, 1.0, 10.0)
        s.score_revision = s.total_score - s.prev_total_score if s.prev_total_score > 0 else 0.0
        # Assign tier
        for thresh, label in TIER_THRESHOLDS:
            if s.total_score >= thresh:
                s.tier = label
                break

        if not s.has_qualitative:
            s.flags.append('Chưa có phân tích định tính')

    apply_tradability_filters(stocks)

    stocks.sort(key=lambda s: s.total_score, reverse=True)
    return stocks


# ─── Output ──────────────────────────────────────────────────────────────────

def write_csv(stocks: list[Stock], path: Path):
    fields = [
        'Ticker', 'Sector', 'Lynch', 'Tier', 'Total Score', 'Base Score', 'Lynch Mult',
        'Score Revision', 'Outlook 1Y', 'Outlook 3Y', 'Outlook Revision',
        'ROE TTM', 'NetProfit Growth TTM', 'NetProfit 5Y CAGR', 'D/E',
        'P/E', 'P/B', 'PEG Score', 'Dividend Yield',
        'Market Cap (B VND)', 'Foreign Room', 'Liquidity (B VND/day)',
        'Buy/Hold/Sell', 'Target Price Avg', 'Current Price',
        'Q ROE', 'Q Growth', 'Q Margin', 'Q Debt', 'Q Liquidity',
        'V PE Sector', 'V PB', 'M Foreign', 'M Momentum',
        'Growth Drivers', 'Key Risks', 'Flags',
    ]
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for s in stocks:
            mc_b = s.market_cap / 1e9 if s.market_cap else 0
            liq_b = s.avg_liquidity_vnd / 1e9 if s.avg_liquidity_vnd else 0
            fr = f'{s.foreign_room_remaining*100:.1f}%' if s.foreign_room_remaining is not None else '—'
            w.writerow({
                'Ticker':              s.ticker,
                'Sector':              s.sector or s.sector_vi or '',
                'Lynch':               s.lynch_category + ('*' if s.lynch_overridden else ''),
                'Tier':                s.tier,
                'Total Score':         f'{s.total_score:.2f}',
                'Base Score':          f'{s.base_score:.2f}',
                'Lynch Mult':          f'{s.lynch_multiplier:.2f}',
                'Score Revision':      f'{s.score_revision:+.2f}' if s.score_revision else '0.00',
                'Outlook 1Y':          s.outlook_1y or '',
                'Outlook 3Y':          s.outlook_3y or '',
                'Outlook Revision':    f'{s.outlook_revision:+d}' if s.outlook_revision else '',
                'ROE TTM':             f'{s.roe:.1f}' if s.roe is not None else '',
                'NetProfit Growth TTM':f'{s.netprofit_growth_ttm:.1f}' if s.netprofit_growth_ttm is not None else '',
                'NetProfit 5Y CAGR':   f'{s.netprofit_5y_cagr:.1f}' if s.netprofit_5y_cagr is not None else '',
                'D/E':                 f'{s.debt_to_equity:.1f}' if s.debt_to_equity is not None else ('bank' if s.is_bank else ''),
                'P/E':                 f'{s.pe:.1f}',
                'P/B':                 f'{s.pb:.2f}',
                'PEG Score':           f'{s.v_peg_s:.1f}',
                'Dividend Yield':      f'{s.dividend_yield:.1f}' if s.dividend_yield is not None else '',
                'Market Cap (B VND)':  f'{mc_b:,.0f}',
                'Foreign Room':        fr,
                'Liquidity (B VND/day)':f'{liq_b:,.1f}',
                'Buy/Hold/Sell':       f'{s.buy_count}/{s.hold_count}/{s.sell_count}',
                'Target Price Avg':    f'{s.target_price_avg:,.0f}' if s.target_price_avg else '',
                'Current Price':       f'{s.current_price:,.0f}',
                'Q ROE':               f'{s.q_roe_s:.1f}',
                'Q Growth':            f'{s.q_growth_s:.1f}',
                'Q Margin':            f'{s.q_margin_s:.1f}',
                'Q Debt':              f'{s.q_debt_s:.1f}',
                'Q Liquidity':         f'{s.q_liquidity_s:.1f}',
                'V PE Sector':         f'{s.v_pe_sector_s:.1f}',
                'V PB':                f'{s.v_pb_s:.1f}',
                'M Foreign':           f'{s.m_foreign_s:.1f}',
                'M Momentum':          f'{s.m_momentum_s:.1f}',
                'Growth Drivers':      s.growth_drivers,
                'Key Risks':           s.key_risks,
                'Flags':               '; '.join(s.flags) if s.flags else '',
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
        sec = s.sector or s.sector_vi or 'Chưa phân loại'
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
    w(f"| **Valuation** | 20% | P/E vs ngành ({WEIGHTS['v_pe_sector']*100:.0f}%), P/E percentile ({WEIGHTS['v_pe_history']*100:.0f}%), P/B vs ngành ({WEIGHTS['v_pb']*100:.0f}%), PEG ({WEIGHTS['v_peg']*100:.0f}%) |")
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
        sec = (s.sector or '—')[:10]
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
        w(f'### {i}. {s.ticker} — {s.sector or "—"}')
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
                w(f'| **{s.ticker}** | {(s.sector or "—")[:12]} | {s.tier} | {s.total_score:.2f} '
                  f'| {(f"{s.gross_margin:.1f}%" if s.gross_margin else "—")} '
                  f'| {(f"{s.netprofit_growth_ttm:+.0f}%" if s.netprofit_growth_ttm is not None else "—")} '
                  f'| {(f"{s.netprofit_5y_cagr:+.1f}%" if s.netprofit_5y_cagr is not None else "—")} '
                  f'| {s.pe:.1f} | {pos} |')
        else:
            w('| Mã | Ngành | Tier | Điểm | TV1Y | ROE | Growth TTM | P/E | DivYield |')
            w('|-----|-------|------|------|------|-----|-----------|-----|----------|')
            for s in group_sorted[:25]:
                w(f'| **{s.ticker}** | {(s.sector or "—")[:12]} | {s.tier} | {s.total_score:.2f} '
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

    print('📊 Scoring...')
    ranked = score_all(stocks)

    print('💾 Writing CSV')
    write_csv(ranked, CSV_OUT)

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


if __name__ == '__main__':
    main()
