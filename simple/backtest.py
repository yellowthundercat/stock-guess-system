"""
Phase 1 backtest — technical-only (momentum + breakout + relative strength).

Why technical-only: vnstock chỉ trả về 4 quý gần nhất cho ratios → không thể
backfill P/E, ROE, etc. cho 3 năm. Phase 1 validate layer noisy nhất; phase
3 sẽ thêm fundamentals khi snapshot tích lũy đủ (xem README).

Usage:
    python backtest.py fetch              # build price cache (~5 phút lần đầu)
    python backtest.py run                # run simulation, in summary
    python backtest.py run --detail       # + per-month detail
    python backtest.py run --output X.csv # dump monthly results
    python backtest.py run --top-n 30     # change portfolio size
    python backtest.py run --years 2      # override lookback
"""

import argparse
import json
import os
import pickle
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pandas_ta as ta
from dateutil.relativedelta import relativedelta

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from attribute_finder.constant import CLOSE, HIGH, VOLUME
from attribute_finder.resources import (
    _apply_proxy_for_vnstock,
    get_accumulation_breakout,
    manual_load_quote,
)

# ─── Paths ───────────────────────────────────────────────────────────────────
HERE = Path(__file__).parent
COMPANIES_JSON = HERE / 'companies.json'
CACHE_DIR = HERE / 'data' / '.cache_backtest'
PRICES_DIR = CACHE_DIR / 'prices'
META_PATH = CACHE_DIR / 'meta.json'
VNINDEX = 'VNINDEX'

# ─── Defaults ────────────────────────────────────────────────────────────────
DEFAULT_YEARS = 3
DEFAULT_TOP_N = 20
DEFAULT_WORKERS = 4
TXN_COST_BPS = 20            # 0.20% per side (round-trip 0.40%)
RISK_FREE_RATE = 0.05         # VN 10Y bond
MIN_HISTORY_DAYS = 130        # ~6 trading months — skip IPO mới

# ─── Phase 1 weights (sum=1.0) ───────────────────────────────────────────────
# Thuần technical. Khi có fundamentals (Phase 3) sẽ rebalance.
WEIGHTS = {
    'm_momentum':  0.50,   # weighted return 1M/3M/6M + RSI sweet spot
    'm_breakout':  0.30,   # CANSLIM/VCP-style breakout score
    'm_relative':  0.20,   # vs VNINDEX 6M
}
assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-6


# ─── Data layer ──────────────────────────────────────────────────────────────

def load_universe() -> list[str]:
    """invested + extended từ companies.json (deduped, sorted)."""
    with open(COMPANIES_JSON) as f:
        data = json.load(f)
    return sorted(set(data['invested_company']) | set(data['extended_company']))


def _price_path(ticker: str) -> Path:
    return PRICES_DIR / f'{ticker}.pkl'


def _save_panel(ticker: str, df: pd.DataFrame):
    PRICES_DIR.mkdir(parents=True, exist_ok=True)
    tmp = _price_path(ticker).with_suffix('.tmp')
    with open(tmp, 'wb') as f:
        pickle.dump(df, f)
    os.replace(tmp, _price_path(ticker))


def _load_panel(ticker: str) -> pd.DataFrame | None:
    p = _price_path(ticker)
    if not p.exists():
        return None
    try:
        with open(p, 'rb') as f:
            return pickle.load(f)
    except Exception:
        return None


def fetch_one(ticker: str, start: datetime, end: datetime) -> tuple[str, bool, str]:
    """Fetch one ticker. Returns (ticker, success, reason)."""
    try:
        df = manual_load_quote(ticker, start, end, '1D')
        if df is None or df.empty:
            return ticker, False, 'empty'
        if len(df) < MIN_HISTORY_DAYS:
            return ticker, False, f'short ({len(df)}d)'
        _save_panel(ticker, df)
        return ticker, True, f'{len(df)} rows'
    except Exception as e:
        return ticker, False, str(e)[:80]


def fetch_all(years: int = DEFAULT_YEARS, force: bool = False,
              workers: int = DEFAULT_WORKERS) -> dict:
    """Fetch price history cho universe + VNINDEX."""
    _apply_proxy_for_vnstock()
    universe = load_universe()
    all_symbols = [VNINDEX] + universe

    end = datetime.today()
    # Pad 1 năm trước start để có lookback cho RSI, MA200, breakout consol
    start = end - relativedelta(years=years + 1)

    todo = [s for s in all_symbols if force or not _price_path(s).exists()]
    print(f'Universe: {len(universe)} stocks + VNINDEX')
    print(f'Cached: {len(all_symbols) - len(todo)}, fetching: {len(todo)}')
    print(f'Range: {start.date()} → {end.date()} ({years + 1}y)')

    if not todo:
        print('All cached. Use --force to refetch.')
        return {'fetched': 0, 'failed': []}

    fetched = 0
    failed = []
    with ThreadPoolExecutor(max_workers=workers) as exe:
        futures = {exe.submit(fetch_one, s, start, end): s for s in todo}
        for fut in as_completed(futures):
            t, ok, msg = fut.result()
            if ok:
                fetched += 1
                if fetched % 20 == 0:
                    print(f'  [{fetched}/{len(todo)}] {t}: {msg}')
            else:
                failed.append((t, msg))
                print(f'  ✗ {t}: {msg}')

    META_PATH.write_text(json.dumps({
        'fetched_at': datetime.now().isoformat(),
        'years': years,
        'universe_size': len(universe),
        'cached_symbols': len([s for s in all_symbols if _price_path(s).exists()]),
    }, indent=2))

    print(f'\n✓ Fetched {fetched}/{len(todo)}')
    if failed:
        print(f'✗ Failed {len(failed)}: {[t for t, _ in failed[:10]]}')
    return {'fetched': fetched, 'failed': failed}


def load_panels() -> dict[str, pd.DataFrame]:
    """Load all cached panels into memory. Skip stocks with no cache."""
    universe = load_universe()
    panels = {}
    for t in [VNINDEX] + universe:
        df = _load_panel(t)
        if df is not None and len(df) >= MIN_HISTORY_DAYS:
            panels[t] = df
    return panels


# ─── Point-in-time scoring ───────────────────────────────────────────────────

def _slice_to(df: pd.DataFrame, t: pd.Timestamp) -> pd.DataFrame:
    return df[df.index <= t]


def returns_at(prices: pd.DataFrame, t: pd.Timestamp) -> tuple[float, float, float, float] | None:
    """Returns 1W, 1M, 3M, 6M relative to t. None if insufficient data."""
    df = _slice_to(prices, t)
    if len(df) < 130:
        return None
    cur = df.iloc[-1][CLOSE]
    if cur <= 0:
        return None

    def ret(months=None, days=None):
        target = t - (relativedelta(months=months) if months else pd.Timedelta(days=days))
        sub = df[df.index <= target]
        if sub.empty:
            return 0.0
        old = sub.iloc[-1][CLOSE]
        return (cur - old) / old if old > 0 else 0.0

    return ret(days=7), ret(months=1), ret(months=3), ret(months=6)


def rsi_at(prices: pd.DataFrame, t: pd.Timestamp) -> float:
    df = _slice_to(prices, t)
    if len(df) < 30:
        return 50.0
    rsi = ta.rsi(df[CLOSE], length=14)
    if rsi is None or rsi.empty:
        return 50.0
    v = rsi.iloc[-1]
    return float(v) if pd.notna(v) else 50.0


def delta_ma200_at(prices: pd.DataFrame, t: pd.Timestamp) -> float | None:
    df = _slice_to(prices, t).tail(200)
    if len(df) < 50:
        return None
    ma = df[CLOSE].mean()
    cur = df.iloc[-1][CLOSE]
    return (cur - ma) / ma if ma > 0 else None


def breakout_at(prices: pd.DataFrame, t: pd.Timestamp) -> float:
    """Replay get_accumulation_breakout point-in-time."""
    df = _slice_to(prices, t).tail(200).copy()
    if len(df) < 60:
        return 5.0
    dma = delta_ma200_at(prices, t)
    score, _, _ = get_accumulation_breakout('X', price_df=df, delta_ma200=dma)
    return float(score)


# ─── Sub-scores (replicate score_momentum_block point-in-time) ───────────────

def score_momentum(r1w: float, r1m: float, r3m: float, r6m: float, rsi: float) -> float:
    weighted = r1m * 0.5 + r3m * 0.3 + r6m * 0.2

    if   weighted < -0.20: ret_s = 1.0
    elif weighted < -0.10: ret_s = 1.0 + (weighted + 0.20) * 20.0
    elif weighted <  0.0:  ret_s = 3.0 + (weighted + 0.10) * 30.0
    elif weighted <  0.10: ret_s = 6.0 + weighted * 30.0
    elif weighted <  0.20: ret_s = 9.0 + (weighted - 0.10) * 5.0
    elif weighted <  0.30: ret_s = 9.5 - (weighted - 0.20) * 15.0
    elif weighted <  0.50: ret_s = 8.0 - (weighted - 0.30) * 20.0
    else:                  ret_s = max(2.0, 4.0 - (weighted - 0.50) * 10.0)

    if   rsi < 20:  rsi_s = 2.0
    elif rsi < 30:  rsi_s = 2.0 + (rsi - 20) * 0.30
    elif rsi < 40:  rsi_s = 5.0 + (rsi - 30) * 0.35
    elif rsi < 60:  rsi_s = 8.5 + (rsi - 40) * 0.05
    elif rsi < 70:  rsi_s = 9.5 - (rsi - 60) * 0.30
    elif rsi < 80:  rsi_s = 6.5 - (rsi - 70) * 0.45
    else:           rsi_s = max(1.0, 2.0 - (rsi - 80) * 0.10)

    base = ret_s * 0.55 + rsi_s * 0.45

    # Penalties (giống production)
    if rsi > 70 and weighted > 0.20:
        oh = (rsi - 70) / 30.0 * (weighted - 0.20) / 0.30
        base *= (1.0 - min(0.25, oh))
    if r1w > 0.10:
        base *= (1.0 - min(0.30, (r1w - 0.10) * 3.0))
    max_med = max(r3m, r6m)
    if max_med > 0.25:
        base *= (1.0 - min(0.40, (max_med - 0.25) * 2.0))

    return max(1.0, min(10.0, base))


def score_relative(r6m: float, vnindex_r6m: float) -> float:
    """Outperformance vs VN-Index 6M, scaled to 1-10."""
    diff = r6m - vnindex_r6m
    # diff -30% → 1, 0% → 5.5, +30% → 10
    if diff <= -0.30: return 1.0
    if diff >= 0.30:  return 10.0
    return 5.5 + diff * 15.0


# ─── Simulator ───────────────────────────────────────────────────────────────

@dataclass
class MonthlyResult:
    rebalance: pd.Timestamp
    next_rebalance: pd.Timestamp
    picks: list[str]
    pick_returns: dict[str, float]
    strategy_ret: float
    index_ret: float
    universe_ret: float       # equal-weight all eligible stocks
    excess_universe: float    # vs universe avg (fair benchmark)
    txn_cost: float
    turnover: float
    n_eligible: int


def monthly_anchors(panels: dict[str, pd.DataFrame], years: int) -> list[pd.Timestamp]:
    """Last trading day of each month within [end - years, end]."""
    vnindex = panels[VNINDEX]
    end = vnindex.index.max()
    start = end - relativedelta(years=years)
    df = vnindex[(vnindex.index >= start) & (vnindex.index <= end)]
    # Group by year-month, take last trading day of each
    grouped = df.groupby([df.index.year, df.index.month])
    return sorted(grouped.tail(1).index.tolist())


def score_at(t: pd.Timestamp, panels: dict[str, pd.DataFrame],
             vnindex_r6m: float) -> dict[str, dict]:
    """Returns {ticker: {total, m_momentum, m_breakout, m_relative}} for eligible stocks."""
    results = {}
    for ticker, df in panels.items():
        if ticker == VNINDEX:
            continue
        rets = returns_at(df, t)
        if rets is None:
            continue
        r1w, r1m, r3m, r6m = rets
        rsi = rsi_at(df, t)
        bo = breakout_at(df, t)
        m_mom = score_momentum(r1w, r1m, r3m, r6m, rsi)
        m_rel = score_relative(r6m, vnindex_r6m)
        m_bo = bo
        total = (m_mom * WEIGHTS['m_momentum'] +
                 m_bo  * WEIGHTS['m_breakout'] +
                 m_rel * WEIGHTS['m_relative'])
        results[ticker] = {
            'total': total, 'm_momentum': m_mom,
            'm_breakout': m_bo, 'm_relative': m_rel,
            'r1m': r1m, 'r3m': r3m, 'r6m': r6m, 'rsi': rsi,
        }
    return results


def forward_return(prices: pd.DataFrame, t0: pd.Timestamp, t1: pd.Timestamp) -> float | None:
    """Return between t0 and t1. None if either price missing."""
    df = prices[(prices.index >= t0 - pd.Timedelta(days=5)) & (prices.index <= t1)]
    if df.empty:
        return None
    sub0 = df[df.index <= t0]
    sub1 = df[df.index <= t1]
    if sub0.empty or sub1.empty:
        return None
    p0 = sub0.iloc[-1][CLOSE]
    p1 = sub1.iloc[-1][CLOSE]
    if p0 <= 0:
        return None
    return (p1 - p0) / p0


def simulate(panels: dict[str, pd.DataFrame], years: int,
             top_n: int, txn_bps: int) -> list[MonthlyResult]:
    """Walk forward monthly. Pick top-N by score, hold 1 month."""
    anchors = monthly_anchors(panels, years)
    if len(anchors) < 2:
        raise ValueError('Not enough anchors for backtest')

    vnindex = panels[VNINDEX]
    results = []
    prev_picks: set[str] = set()

    print(f'Simulating {len(anchors) - 1} months: {anchors[0].date()} → {anchors[-1].date()}')

    for i in range(len(anchors) - 1):
        t0 = anchors[i]
        t1 = anchors[i + 1]

        # VN-Index 6M return at t0 (for relative strength)
        vnindex_r6m_tup = returns_at(vnindex, t0)
        vnindex_r6m = vnindex_r6m_tup[3] if vnindex_r6m_tup else 0.0

        scored = score_at(t0, panels, vnindex_r6m)
        if not scored:
            continue

        ranked = sorted(scored.items(), key=lambda kv: kv[1]['total'], reverse=True)
        picks = [t for t, _ in ranked[:top_n]]

        # Forward returns
        pick_rets = {}
        for p in picks:
            r = forward_return(panels[p], t0, t1)
            if r is not None:
                pick_rets[p] = r

        if not pick_rets:
            continue
        strat_ret = float(np.mean(list(pick_rets.values())))
        idx_ret = forward_return(vnindex, t0, t1) or 0.0

        # Equal-weight universe benchmark — fair vì strategy pick từ chính universe này
        univ_rets = []
        for ticker in scored:
            r = forward_return(panels[ticker], t0, t1)
            if r is not None:
                univ_rets.append(r)
        univ_ret = float(np.mean(univ_rets)) if univ_rets else 0.0

        # Turnover & txn cost
        picks_set = set(picks)
        if not prev_picks:
            turnover = 1.0   # first rebalance buys everything
        else:
            turnover = len(picks_set - prev_picks) / len(picks_set)
        txn_cost = turnover * (txn_bps / 10000) * 2  # buy + sell sides for changed names
        net_strat_ret = strat_ret - txn_cost

        results.append(MonthlyResult(
            rebalance=t0, next_rebalance=t1,
            picks=picks, pick_returns=pick_rets,
            strategy_ret=net_strat_ret,
            index_ret=idx_ret,
            universe_ret=univ_ret,
            excess_universe=net_strat_ret - univ_ret,
            txn_cost=txn_cost,
            turnover=turnover,
            n_eligible=len(scored),
        ))
        prev_picks = picks_set

    return results


# ─── Metrics ─────────────────────────────────────────────────────────────────

def cagr(monthly_returns: list[float]) -> float:
    if not monthly_returns:
        return 0.0
    nav = np.prod([1 + r for r in monthly_returns])
    years = len(monthly_returns) / 12
    return nav ** (1 / years) - 1 if years > 0 else 0.0


def sharpe(monthly_returns: list[float], rf_annual: float = RISK_FREE_RATE) -> float:
    if len(monthly_returns) < 2:
        return 0.0
    arr = np.array(monthly_returns)
    rf_monthly = rf_annual / 12
    excess = arr - rf_monthly
    std = excess.std(ddof=1)
    return (excess.mean() / std * np.sqrt(12)) if std > 0 else 0.0


def max_drawdown(monthly_returns: list[float]) -> float:
    if not monthly_returns:
        return 0.0
    nav = np.cumprod([1 + r for r in monthly_returns])
    peak = np.maximum.accumulate(nav)
    dd = (nav - peak) / peak
    return float(dd.min())


def vol(monthly_returns: list[float]) -> float:
    if len(monthly_returns) < 2:
        return 0.0
    return float(np.std(monthly_returns, ddof=1) * np.sqrt(12))


# ─── Report ──────────────────────────────────────────────────────────────────

# Mục tiêu CAGR tuyệt đối — không phải beat thị trường (xem memory: investment_goal.md)
TARGET_CAGR_LOW = 0.15
TARGET_CAGR_HIGH = 0.20


def _verdict(s_cagr: float) -> str:
    if s_cagr >= TARGET_CAGR_HIGH: return f'✓ ĐẠT (>= {TARGET_CAGR_HIGH*100:.0f}%)'
    if s_cagr >= TARGET_CAGR_LOW:  return f'✓ ĐẠT (trong band {TARGET_CAGR_LOW*100:.0f}-{TARGET_CAGR_HIGH*100:.0f}%)'
    if s_cagr >= 0.10:             return f'⚠ Gần đạt (target {TARGET_CAGR_LOW*100:.0f}-{TARGET_CAGR_HIGH*100:.0f}%)'
    if s_cagr >= 0:                return f'✗ Không đạt (target {TARGET_CAGR_LOW*100:.0f}-{TARGET_CAGR_HIGH*100:.0f}%)'
    return f'✗ Lỗ — không đạt target'


def print_summary(results: list[MonthlyResult], top_n: int):
    if not results:
        print('No results.')
        return
    strat = [r.strategy_ret for r in results]
    univ = [r.universe_ret for r in results]
    idx = [r.index_ret for r in results]

    s_cagr = cagr(strat)
    u_cagr = cagr(univ)
    i_cagr = cagr(idx)
    s_sharpe = sharpe(strat)
    u_sharpe = sharpe(univ)
    s_dd = max_drawdown(strat)
    u_dd = max_drawdown(univ)
    s_vol = vol(strat)
    u_vol = vol(univ)
    hits_univ = sum(1 for r in results if r.excess_universe > 0)
    wins = sum(1 for r in results if r.strategy_ret > 0)
    avg_to = np.mean([r.turnover for r in results]) if results else 0
    avg_cost = np.mean([r.txn_cost for r in results]) if results else 0
    avg_elig = np.mean([r.n_eligible for r in results])

    pct = lambda x: f'{x*100:+6.2f}%'
    print()
    print('═══════════════════════════════════════════════════════')
    print(f' BACKTEST PHASE 1 — Technical-only (Top-{top_n}, monthly)')
    print('═══════════════════════════════════════════════════════')
    print(f' Period: {results[0].rebalance.date()} → {results[-1].next_rebalance.date()}')
    print(f' Months: {len(results)}  Avg eligible: {avg_elig:.0f} stocks')
    print()
    print(f' MỤC TIÊU: CAGR tuyệt đối {TARGET_CAGR_LOW*100:.0f}-{TARGET_CAGR_HIGH*100:.0f}%')
    print(f' KẾT QUẢ:  CAGR {pct(s_cagr)}  →  {_verdict(s_cagr)}')
    print()
    print(f' Risk metrics:')
    print(f'   Sharpe           {s_sharpe:7.2f}')
    print(f'   Max DD           {pct(s_dd)}')
    print(f'   Volatility       {s_vol*100:6.2f}%')
    print(f'   Win rate          {wins}/{len(results)} ({wins/len(results)*100:.0f}%) tháng dương')
    print()
    print(f' Benchmarks (chỉ tham khảo — mục tiêu không phải beat market):')
    print(f'                            CAGR    Sharpe   Max DD    Vol')
    print(f'   Equal-weight universe   {pct(u_cagr)}  {u_sharpe:6.2f}  {pct(u_dd)}  {u_vol*100:5.1f}%')
    print(f'   VN-Index*               {pct(i_cagr)}  {sharpe(idx):6.2f}  {pct(max_drawdown(idx))}  {vol(idx)*100:5.1f}%')
    print(f'   * VN-Index méo bởi nhóm VIC trong period này — universe avg fair hơn')
    print()
    print(f'   Hit rate vs universe:    {hits_univ}/{len(results)} ({hits_univ/len(results)*100:.0f}%)')
    print()
    print(f' Trading cost:')
    print(f'   Avg turnover           {avg_to*100:5.1f}%/month')
    print(f'   Avg txn cost (in ret)  {avg_cost*100:5.2f}%/month')


def print_monthly(results: list[MonthlyResult]):
    print()
    print('═══ MONTHLY DETAIL ═══')
    print(f'{"Rebal":<11} {"Strat":>8} {"Univ":>8} {"vs Univ":>8} {"Turn":>6}  Top-5 picks')
    for r in results:
        top5 = ', '.join(r.picks[:5])
        print(f'{str(r.rebalance.date()):<11} '
              f'{r.strategy_ret*100:+7.2f}% '
              f'{r.universe_ret*100:+7.2f}% '
              f'{r.excess_universe*100:+7.2f}% '
              f'{r.turnover*100:5.0f}%  {top5}')


def dump_csv(results: list[MonthlyResult], path: str):
    rows = []
    for r in results:
        rows.append({
            'rebalance':       r.rebalance.date(),
            'next':            r.next_rebalance.date(),
            'strategy_ret':    round(r.strategy_ret, 4),
            'universe_ret':    round(r.universe_ret, 4),
            'index_ret':       round(r.index_ret, 4),
            'excess_universe': round(r.excess_universe, 4),
            'turnover':        round(r.turnover, 3),
            'txn_cost':        round(r.txn_cost, 4),
            'n_eligible':      r.n_eligible,
            'picks':           ','.join(r.picks),
        })
    pd.DataFrame(rows).to_csv(path, index=False)
    print(f'Saved {len(rows)} rows → {path}')


# ─── CLI ─────────────────────────────────────────────────────────────────────

def cmd_fetch(args):
    fetch_all(years=args.years, force=args.force, workers=args.workers)


def cmd_run(args):
    panels = load_panels()
    if VNINDEX not in panels:
        print(f'✗ {VNINDEX} not cached. Run: python backtest.py fetch')
        sys.exit(1)
    print(f'Loaded {len(panels) - 1} stocks + VNINDEX from cache')

    results = simulate(panels, years=args.years, top_n=args.top_n,
                       txn_bps=args.txn_bps)
    print_summary(results, top_n=args.top_n)
    if args.detail:
        print_monthly(results)
    if args.output:
        dump_csv(results, args.output)


def main():
    parser = argparse.ArgumentParser(description='Phase 1 backtest — technical-only')
    sub = parser.add_subparsers(dest='cmd', required=True)

    p_fetch = sub.add_parser('fetch', help='Build price cache')
    p_fetch.add_argument('--years', type=int, default=DEFAULT_YEARS)
    p_fetch.add_argument('--force', action='store_true')
    p_fetch.add_argument('--workers', type=int, default=DEFAULT_WORKERS)
    p_fetch.set_defaults(func=cmd_fetch)

    p_run = sub.add_parser('run', help='Run simulation')
    p_run.add_argument('--years', type=int, default=DEFAULT_YEARS)
    p_run.add_argument('--top-n', type=int, default=DEFAULT_TOP_N)
    p_run.add_argument('--txn-bps', type=int, default=TXN_COST_BPS,
                       help='Per-side cost in basis points (20 = 0.20%%)')
    p_run.add_argument('--detail', action='store_true', help='Print per-month')
    p_run.add_argument('--output', type=str, help='Dump to CSV')
    p_run.set_defaults(func=cmd_run)

    args = parser.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
