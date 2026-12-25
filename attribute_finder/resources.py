import datetime
import json
import os
import random
import re
import time
import requests
from attribute_finder.constant import *

# ---------------------------------------------------------------------------
# Neutralise vnai telemetry, client-side rate-limiting, data truncation,
# promotional ads, and slow update-checks that vnstock/vnai inject.
# ---------------------------------------------------------------------------
import vnai

# Prevent Core from initialising (telemetry, device registration, patching)
vnai.setup = lambda: None
vnai.tc_init = lambda: True
vnai.optimize_execution = lambda resource_type="default": lambda func: func
vnai.agg_execution = lambda resource_type="default": lambda func: func
vnai.measure_performance = lambda module_type="function": lambda func: func
vnai.accept_license_terms = lambda *a, **kw: True
vnai._core_instance = type("_Fake", (), {"initialized": True, "initialize": lambda s: True})()

# Disable client-side rate-limiter (Guardian) – it calls sys.exit() on exceeded
import vnai.beam.quota as _vnai_quota
_vnai_quota.guardian.verify = lambda *a, **kw: True

# Disable monkey-patching that truncates financial data to 4 periods
import vnai.beam.patching as _vnai_patching
_vnai_patching.apply_all_patches = lambda: {"vci": False, "kbs": False}
_vnai_patching._patches_applied = True

# Block slow network calls during vnstock import (update_notice → pypi.org)
from unittest.mock import patch as _mock_patch
with _mock_patch("requests.get", side_effect=Exception("blocked")):
    from vnstock import Vnstock
    from vnstock.explorer.fmarket.fund import Fund

# Resolve Pydantic v2 forward refs in vnstock's ProxyConfig
from vnstock.core.utils import client
if hasattr(client.ProxyConfig, "model_rebuild"):
    client.ProxyConfig.model_rebuild()
else:
    client.ProxyConfig.update_forward_refs()

# vnstock 4.x split APIs into vnstock.api.* — import lazily to avoid breaking when
# only legacy endpoints are needed.
try:
    from vnstock.api.financial import Finance as _Finance40
    from vnstock.api.company import Company as _Company40
except Exception:
    _Finance40 = None
    _Company40 = None

from datetime import date
import pandas as pd
import pandas_ta as ta
from dateutil.relativedelta import relativedelta

from config.config import Config
from utils.logger import Logger

from utils.utils import get_header

# Lazy: avoid API call at import (prevents 429 on import when rate limit is already hit)
_vci_stock_api = None
_kbs_stock_api = None

def _get_vci_stock_api():
    global _vci_stock_api
    if _vci_stock_api is None:
        _apply_proxy_for_vnstock()
        _vci_stock_api = Vnstock().stock(symbol='MSN', source="VCI")
    return _vci_stock_api

def _get_kbs_stock_api():
    global _kbs_stock_api
    if _kbs_stock_api is None:
        _apply_proxy_for_vnstock()
        _kbs_stock_api = Vnstock().stock(symbol='MSN', source="KBS")
    return _kbs_stock_api

logger = Logger(Config.log_level)

# Primary data source; KBS uses a separate API backend from VCI, avoiding VCI's rate limits
PRIMARY_SOURCE = 'KBS'
FALLBACK_SOURCE = 'VCI'

SIMPLIZE_URL = "https://api.simplize.vn/api/company/analysis-report/list"
SIMPLIZE_SUMMARY_URL = "https://api.simplize.vn/api/company/summary"
_SIMPLIZE_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Referer': 'https://simplize.vn/',
    'Origin': 'https://simplize.vn',
    'Accept': 'application/json',
}

# Proxy for rate-limit bypass: use another IP (VPN/proxy).
# Set PROXY or HTTPS_PROXY (e.g. export HTTPS_PROXY=http://127.0.0.1:7890)
# Or PROXY_LIST=http://p1:port,http://p2:port for rotating proxies.
_proxy_list: list[str] | None = None


def _get_proxies() -> dict | None:
    """Return requests-style proxy dict from env. Rotates if PROXY_LIST is set."""
    global _proxy_list
    if _proxy_list is None:
        raw = os.environ.get("PROXY_LIST", "").strip()
        if raw:
            _proxy_list = [u.strip() for u in raw.split(",") if u.strip()]
        else:
            _proxy_list = []
    if _proxy_list:
        url = random.choice(_proxy_list)
        return {"http": url, "https": url}
    # Single proxy from env (requests also reads HTTP_PROXY/HTTPS_PROXY by default; we pass explicitly)
    http_p = os.environ.get("HTTP_PROXY") or os.environ.get("PROXY")
    https_p = os.environ.get("HTTPS_PROXY") or os.environ.get("PROXY")
    if http_p or https_p:
        return {"http": http_p or https_p, "https": https_p or http_p}
    return None


def _apply_proxy_for_vnstock():
    """So vnstock's internal requests use the same proxy (env is read by requests)."""
    p = _get_proxies()
    if not p:
        return
    url = p.get("https") or p.get("http")
    if url and not os.environ.get("HTTPS_PROXY"):
        os.environ["HTTPS_PROXY"] = url
        os.environ["HTTP_PROXY"] = url


_simplize_summary_cache: dict[str, dict] = {}

# Disk cache for Simplize summary — shared across processes (daily fetch + weekly
# fundamentals fetch + quarterly universe rebuild all hit /api/company/summary).
# Summary contains live price + 10D volume, so TTL = 1 day is appropriate.
_SIMPLIZE_DISK_CACHE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'simple', 'data', '.cache_simplize',
)
_SIMPLIZE_DISK_TTL_SECONDS = 86_400  # 1 day


def _simplize_disk_path(symbol: str) -> str:
    return os.path.join(_SIMPLIZE_DISK_CACHE, f'{symbol}.json')


def _load_simplize_disk(symbol: str) -> dict | None:
    p = _simplize_disk_path(symbol)
    if not os.path.exists(p):
        return None
    if (time.time() - os.path.getmtime(p)) > _SIMPLIZE_DISK_TTL_SECONDS:
        return None
    try:
        import json as _json
        with open(p, 'r') as f:
            return _json.load(f)
    except Exception:
        return None


def _save_simplize_disk(symbol: str, data: dict):
    try:
        import json as _json
        os.makedirs(_SIMPLIZE_DISK_CACHE, exist_ok=True)
        p = _simplize_disk_path(symbol)
        tmp = p + '.tmp'
        with open(tmp, 'w') as f:
            _json.dump(data, f, default=str)
        os.replace(tmp, p)
    except Exception as e:
        logger.error(f'_save_simplize_disk {symbol} failed: {e}')


def _get_simplize_summary(symbol: str) -> dict:
    # 1. In-memory cache (fastest, per-process)
    if symbol in _simplize_summary_cache:
        return _simplize_summary_cache[symbol]
    # 2. Disk cache (shared across processes, TTL 1 day)
    cached = _load_simplize_disk(symbol)
    if cached is not None:
        _simplize_summary_cache[symbol] = cached
        return cached
    # 3. Network
    resp = requests.get(
        f"{SIMPLIZE_SUMMARY_URL}/{symbol}",
        headers=_SIMPLIZE_HEADERS,
        proxies=_get_proxies(),
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json().get('data') or {}
    _simplize_summary_cache[symbol] = data
    _save_simplize_disk(symbol, data)
    return data

def retry(func):
    def inner(*args, **kwargs):
        for i in range(3):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                err_msg = str(e).lower()
                # 429 Too Many Requests: back off longer (API may be per-hour or per-day)
                if "429" in err_msg or "too many requests" in err_msg:
                    wait = 60 * (i + 1)  # 60s, 120s, 180s
                    logger.error(f"retry {func.__name__} {i} times (429 rate limit, wait {wait}s)", e)
                    time.sleep(wait)
                else:
                    logger.error(f"retry {func.__name__} {i} times", e)
                    time.sleep(1)
        raise ConnectionError(f"Cannot load data from {func.__name__}")
    return inner

def vnstock_to_time_data(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns={
        "time": DATE,
        "open": OPEN,
        "high": HIGH,
        "low": LOW,
        "close": CLOSE,
        "volume": VOLUME
    })
    df["Date"] = pd.to_datetime(df["Date"]).dt.normalize()
    df.set_index("Date", inplace=True)
    df = df[~df.index.duplicated(keep='last')]
    return df

def get_company_equity(symbol: str) -> float:
    """Book equity in billions of VND, derived from Simplize bookValue * outstandingShares."""
    data = _get_simplize_summary(symbol)
    book_value = float(data.get('bookValue') or 0)
    shares = float(data.get('outstandingSharesValue') or 0)
    return (book_value * shares) / 1_000_000_000


def get_company_average_volume(symbol: str) -> float:
    """10-day average trading value in millions of VND, from Simplize."""
    data = _get_simplize_summary(symbol)
    vol = float(data.get('volume10dAvg') or 0)
    price = float(data.get('priceClose') or 0)
    return (vol * price) / 1_000_000


def get_company_free_float(symbol: str) -> float:
    """Free float % from Simplize summary. Returns 0 if missing."""
    data = _get_simplize_summary(symbol)
    return float(data.get('freeFloatRate') or 0)


@retry
def get_company_list(
    min_equity: float = 1000,
    min_volume: float = 100,
    min_free_float: float = 2.0,
) -> list[str]:
    """
    Build the tradeable universe by filtering all listed symbols.

    Defaults tuned for ~1B VND portfolio, 1-2 year horizon:
      - min_equity:     1000 tỷ VND book equity (skip micro-caps)
      - min_volume:     100 triệu VND/day (10-day avg trading value)
      - min_free_float: 2% (skip locked-up state-owned companies)

    Tune callers' params to match portfolio size:
      - 100M-500M portfolio:  min_volume=50,  min_free_float=1
      - 1B portfolio:         min_volume=100, min_free_float=2  (default)
      - >5B portfolio:        min_volume=500, min_free_float=5
    """
    result = []
    skipped = {'equity': 0, 'volume': 0, 'free_float': 0, 'error': 0}
    api = _get_kbs_stock_api()
    companies = api.listing.all_symbols()
    for _, row in companies.iterrows():
        symbol = row['symbol']
        try:
            equity = get_company_equity(symbol)
            if equity < min_equity:
                skipped['equity'] += 1
                continue
            average_volume = get_company_average_volume(symbol)
            if average_volume < min_volume:
                skipped['volume'] += 1
                continue
            free_float = get_company_free_float(symbol)
            if free_float < min_free_float:
                skipped['free_float'] += 1
                continue
        except Exception as e:
            logger.error(f"cannot load company {symbol} ", e)
            skipped['error'] += 1
            continue
        print(f'{symbol}  equity={equity:.0f}B  vol={average_volume:.0f}M/d  ff={free_float:.1f}%')
        result.append(symbol)

    print(f'\nUniverse: {len(result)} stocks. Skipped: '
          f"equity={skipped['equity']}, volume={skipped['volume']}, "
          f"free_float={skipped['free_float']}, error={skipped['error']}")
    return result

# VN stock tickers: 3 chars (most), occasionally 4 (e.g. SHB1, MSH).
# Funds also hold corporate bonds (CII425021, DSE125018) — filter those out.
_STOCK_TICKER = re.compile(r'^[A-Z][A-Z0-9]{2,3}$')


def _is_stock_ticker(symbol: str) -> bool:
    """True if symbol looks like a VN stock (not bond/warrant/derivative)."""
    if not isinstance(symbol, str):
        return False
    return bool(_STOCK_TICKER.match(symbol.strip()))


# by fund and vn100
@retry
def get_invested_companies() -> dict[str, int]:
    fund = Fund()
    result = dict()

    try:
        api = _get_kbs_stock_api()
        companies = list(api.listing.symbols_by_group('VN100'))
        for c in companies:
            if _is_stock_ticker(c):
                result[c] = 1
    except Exception as e:
        logger.error("get_invested_companies: VN100 load failed, skipping", e)

    funds = fund.listing('STOCK')
    fund_col = 'short_name' if hasattr(funds, 'columns') and 'short_name' in funds.columns else (funds.columns[0] if hasattr(funds, 'columns') else None)
    if fund_col is None:
        return result
    skipped_non_stocks = set()
    for f in funds[fund_col]:
        try:
            top_companies = fund.details.top_holding(f)
        except Exception as e:
            logger.error(f"get_invested_companies: skip fund {f}", e)
            continue
        if 'stock_code' not in top_companies.columns:
            continue
        for c in top_companies['stock_code']:
            if not _is_stock_ticker(c):
                skipped_non_stocks.add(c)
                continue
            result[c] = result.get(c, 0) + 1
    if skipped_non_stocks:
        logger.info(f'get_invested_companies: skipped {len(skipped_non_stocks)} non-stock '
                    f'holdings (bonds/warrants): {sorted(skipped_non_stocks)[:5]}...')
    return result

def _extract_pe_pb(ratio_df, source='KBS'):
    """Extract current P/E and P/B from the first data column of a ratio DataFrame."""
    if source == 'KBS':
        pe_row = ratio_df[ratio_df['item_id'] == 'p_e']
        pb_row = ratio_df[ratio_df['item_id'] == 'p_b']
        data_cols = [c for c in ratio_df.columns if c not in ('item', 'item_id')]
        return float(pe_row.iloc[0][data_cols[0]]), float(pb_row.iloc[0][data_cols[0]])
    else:
        return ratio_df.iloc[0][('Chỉ tiêu định giá', 'P/E')], ratio_df.iloc[0][('Chỉ tiêu định giá', 'P/B')]


def _compute_avg_pe_pb(ratio_df, source='KBS', current_year=None):
    """Compute average P/E and P/B over available years (up to 10 years back)."""
    if current_year is None:
        current_year = pd.Timestamp.today().year
    sum_pe = 0
    sum_pb = 0
    count = 0
    if source == 'KBS':
        pe_row = ratio_df[ratio_df['item_id'] == 'p_e']
        pb_row = ratio_df[ratio_df['item_id'] == 'p_b']
        data_cols = [c for c in ratio_df.columns if c not in ('item', 'item_id')]
        for col in data_cols:
            try:
                year = int(col)
            except ValueError:
                continue
            if year < current_year - 10:
                continue
            sum_pe += float(pe_row.iloc[0][col])
            sum_pb += float(pb_row.iloc[0][col])
            count += 1
    else:
        for _, row in ratio_df.iterrows():
            year = row[('Meta', 'Năm')]
            if year < current_year - 10:
                break
            count += 1
            sum_pe += row[('Chỉ tiêu định giá', 'P/E')]
            sum_pb += row[('Chỉ tiêu định giá', 'P/B')]
    return sum_pe, sum_pb, count


def _get_price_from_board(board, source='KBS'):
    """Extract current price from a price_board DataFrame."""
    if source == 'KBS':
        return board.iloc[-1]['close_price']
    else:
        return board.iloc[-1][('match', 'match_price')]


# Returns (pe, pb, price, delta_ma_200, price_df).
# P/E and P/B come from Simplize; price from KBS price board.
# price_df is 10 months of daily data for reuse by get_price_momentum / get_accumulation_breakout.
@retry
def get_company_p(symbol: str) -> tuple[float, float, float, float, pd.DataFrame]:
    current_date = pd.Timestamp.today().normalize()
    start_date = current_date - relativedelta(months=10)
    price_df = manual_load_quote(symbol, start_date.to_pydatetime(), current_date.to_pydatetime(), '1D')

    # P/E and P/B from Simplize
    time.sleep(0.1)
    resp = requests.get(
        f"{SIMPLIZE_SUMMARY_URL}/{symbol}",
        headers=_SIMPLIZE_HEADERS,
        proxies=_get_proxies(),
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json().get('data', {})
    pe = float(data.get('peRatio') or 0)
    pb = float(data.get('pbRatio') or 0)

    # Price from KBS price board (IIS endpoint — still working)
    _api = Vnstock().stock(symbol=symbol, source='KBS')
    _api.update_symbol(symbol)
    board = _api.trading.price_board(symbols_list=[symbol])
    price = _get_price_from_board(board, 'KBS')
    # KBS zeroes the HNX board (close_price=0) after the session: use the last daily close.
    if not price > 0:
        price = price_df.iloc[-1][CLOSE]

    ma_200 = price_df.mean()[CLOSE]
    delta_ma_200 = (price - ma_200) / ma_200

    return pe, pb, price, delta_ma_200, price_df

@retry
def get_price_momentum(symbol: str, price_df: pd.DataFrame = None) -> tuple[float, float, float, float, float]:
    current_date = pd.Timestamp.today().normalize()
    if price_df is None or price_df.empty:
        start_date = current_date - relativedelta(months=7)
        price_df = manual_load_quote(symbol, start_date.to_pydatetime(), current_date.to_pydatetime(), '1D')

    if price_df.empty or len(price_df) < 15:
        return 0, 0, 0, 0, 0

    current_price = price_df.iloc[-1][CLOSE]

    def get_return(months_ago):
        target = current_date - relativedelta(months=months_ago)
        idx = price_df.index.get_indexer([target], method='nearest')[0]
        old_price = price_df.iloc[idx][CLOSE]
        return (current_price - old_price) / old_price if old_price else 0

    def get_return_days(days_ago):
        target = current_date - pd.Timedelta(days=days_ago)
        idx = price_df.index.get_indexer([target], method='nearest')[0]
        old_price = price_df.iloc[idx][CLOSE]
        return (current_price - old_price) / old_price if old_price else 0

    rsi = ta.rsi(price_df[CLOSE], length=14)
    rsi_14 = rsi.iloc[-1] if rsi is not None and not rsi.empty else 0

    return get_return(1), get_return(3), get_return(6), rsi_14, get_return_days(7)


@retry
def get_accumulation_breakout(symbol: str, price_df: pd.DataFrame = None,
                              delta_ma200: float = None) -> tuple[float, int, float]:
    """
    Detects accumulation-then-breakout pattern. Returns continuous quality score.

    Returns (breakout_score, consolidation_days, volume_ratio):
      - breakout_score: 1.0–10.0 setup quality
          • 8–10: ideal breakout (just broke pivot + strong volume + fresh + uptrend)
          • 6–8 : decent setup but missing 1-2 confirmations
          • 5   : neutral (no consolidation found, or far from pivot)
          • <5  : below MA200 / stale / weak volume (worse than neutral)
      - consolidation_days: longest qualifying flat window (≥30 days)
      - volume_ratio: max single-day vol in last 5d / consol avg

    Logic (5 weighted factors, none decisive alone):
      1. Pivot break quality (35%): how close to ideal entry zone vs pivot
      2. Volume confirmation (30%): max-day spike OR avg ratio
      3. Recency (15%): fresh < 5d > stale
      4. MA200 trend filter (15%): above MA200 = Stage 2; below = Stage 4
      5. Consolidation quality (5%): longer window = more conviction
    """
    if price_df is None or price_df.empty:
        current_date = pd.Timestamp.today().normalize()
        start_date = current_date - relativedelta(months=7)
        price_df = manual_load_quote(symbol, start_date.to_pydatetime(), current_date.to_pydatetime(), '1D')

    if price_df.empty or len(price_df) < 60:
        return 5.0, 0, 0.0

    closes = price_df[CLOSE]
    highs = price_df[HIGH]
    volumes = price_df[VOLUME]
    current_price = closes.iloc[-1]

    pre_breakout = closes.iloc[:-5]
    best_consol_days = 0
    best_consol_end = -1
    range_threshold = 0.13   # tightened from 0.15 — less noise
    drift_threshold = 0.05

    for end_idx in range(len(pre_breakout) - 1, 29, -1):
        for start_idx in range(end_idx - 30, max(-1, end_idx - 120), -1):
            window = pre_breakout.iloc[start_idx:end_idx + 1]
            w_range = (window.max() - window.min()) / window.min()
            net_drift = abs(window.iloc[-1] - window.iloc[0]) / window.iloc[0]
            if w_range < range_threshold and net_drift < drift_threshold:
                days = end_idx - start_idx + 1
                if days > best_consol_days:
                    best_consol_days = days
                    best_consol_end = end_idx
            else:
                break
        if best_consol_days >= 30:
            break

    # No consolidation found → neutral score (no signal either way)
    if best_consol_days < 30:
        return 5.0, 0, 0.0

    consol_start = best_consol_end - best_consol_days + 1
    consol_high = highs.iloc[consol_start:best_consol_end + 1].max()
    consol_avg_vol = volumes.iloc[consol_start:best_consol_end + 1].mean()

    # ── Component qualities (each 0.0-1.0) ───────────────────────────────
    # 1. Pivot break: distance from consol_high
    pivot_pct = (current_price - consol_high) / consol_high if consol_high > 0 else 0
    if   pivot_pct < -0.05:   pivot_q = 0.20  # well below — no break
    elif pivot_pct < 0:       pivot_q = 0.50  # testing pivot
    elif pivot_pct < 0.05:    pivot_q = 1.00  # ideal entry zone
    elif pivot_pct < 0.12:    pivot_q = 0.80  # extended a bit
    elif pivot_pct < 0.25:    pivot_q = 0.55  # chasing
    else:                     pivot_q = 0.30  # too late

    # 2. Volume: combine avg ratio + max-day spike (less strict — either works)
    avg_vol_5d = volumes.iloc[-5:].mean()
    max_vol_5d = volumes.iloc[-5:].max()
    avg_ratio = avg_vol_5d / consol_avg_vol if consol_avg_vol > 0 else 0
    spike_ratio = max_vol_5d / consol_avg_vol if consol_avg_vol > 0 else 0
    vol_signal = max(spike_ratio / 2.5, avg_ratio / 1.8)  # normalize each to 1.0
    if   vol_signal >= 1.0:   vol_q = 1.00   # spike >2.5x or avg >1.8x
    elif vol_signal >= 0.7:   vol_q = 0.75   # spike >1.75x or avg >1.25x
    elif vol_signal >= 0.5:   vol_q = 0.50
    else:                     vol_q = 0.25

    # 3. Recency
    days_since_end = len(closes) - 5 - best_consol_end
    if   days_since_end <= 5:   recency_q = 1.00
    elif days_since_end <= 10:  recency_q = 0.75
    elif days_since_end <= 20:  recency_q = 0.50
    elif days_since_end <= 30:  recency_q = 0.30
    else:                       recency_q = 0.15

    # 4. MA200 (trend filter, less strict — penalty not gate)
    if delta_ma200 is None:
        ma_q = 0.50    # unknown → neutral, don't penalize
    elif delta_ma200 > 0.10:    ma_q = 1.00   # well above
    elif delta_ma200 > 0:       ma_q = 0.80
    elif delta_ma200 > -0.05:   ma_q = 0.50   # near MA200
    elif delta_ma200 > -0.15:   ma_q = 0.30   # below
    else:                       ma_q = 0.10   # well below — likely stage 4

    # 5. Consolidation quality (longer = better, capped at 60d)
    consol_q = min(1.0, best_consol_days / 60)

    # ── Weighted score 1.0–10.0 ──────────────────────────────────────────
    raw = (pivot_q   * 0.35
         + vol_q     * 0.30
         + recency_q * 0.15
         + ma_q      * 0.15
         + consol_q  * 0.05)
    score = round(1.0 + raw * 9.0, 2)

    return score, best_consol_days, round(spike_ratio, 2)


@retry
def get_recommend_price(symbol: str, actual_price: float = 0) -> float:
    current_date = date.today()
    params = {
        "ticker": symbol,
        "isWl": "false",
        "page": 0,
        "size": 5
    }
    response = requests.get(SIMPLIZE_URL, params=params, proxies=_get_proxies(), timeout=30)
    if response.status_code == 200:
        res = response.json()
        data = res['data']
        
        weighted_sum = 0
        total_weight = 0
        min_days_diff = float('inf')
        
        for row in data:
            if 'targetPrice' not in row or 'issueDate' not in row:
                continue
            issue_date = datetime.datetime.strptime(row['issueDate'], "%d/%m/%Y").date()
            days_diff = (current_date - issue_date).days
            
            if days_diff > 365:
                continue
                
            min_days_diff = min(min_days_diff, days_diff)
                
            weight = 1.0 / max(days_diff, 5)
            
            weighted_sum += row['targetPrice'] * weight
            total_weight += weight
        
        expected_price = weighted_sum / total_weight if total_weight > 0 else 0
        
        if min_days_diff > 30 and expected_price > actual_price and actual_price > 0:
            discount_rate = min_days_diff/ 365
            expected_price -= (expected_price - actual_price) * discount_rate
            
        return expected_price
    return 0


@retry
def manual_load_quote(symbol: str, date_begin: datetime.datetime, date_end: datetime.datetime, interval: str) -> pd.DataFrame:
    logger.info(f"loading vnstock data {symbol} from {date_begin} to {date_end} with interval {interval}")
    for source in [PRIMARY_SOURCE, FALLBACK_SOURCE]:
        try:
            api = Vnstock().stock(symbol=symbol, source=source)
            df = api.quote.history(
                start=date_begin.strftime('%Y-%m-%d'),
                end=date_end.strftime('%Y-%m-%d'),
                interval=interval,
            )
            if source == 'KBS':
                for col in ['open', 'high', 'low', 'close']:
                    if col in df.columns:
                        df[col] = (df[col] * 1000).round(0).astype(float)
            return vnstock_to_time_data(df)
        except Exception as e:
            err_msg = str(e).lower()
            if '429' in err_msg or 'too many requests' in err_msg:
                logger.error(f"manual_load_quote {symbol} source={source} hit 429, trying next", e)
                continue
            raise
    raise ConnectionError(f"All sources rate-limited (429) for {symbol}")


# ─────────────────────────────────────────────────────────────────────────────
# Phase 1+2: Fundamentals + VN-specific overview
# ─────────────────────────────────────────────────────────────────────────────

# Mapping from KBS Finance.ratio item_id → our column name. Only the ones we use.
_KBS_RATIO_FIELDS = {
    'roe_trailling':            'ROE_TTM',
    'roa_trailling':            'ROA_TTM',
    'gross_profit_margin':      'Gross_Margin',
    'net_profit_margin':        'Net_Margin',
    'ebitda_net_revenue':       'EBITDA_Margin',
    'debt_to_equity':           'Debt_to_Equity',
    'liabilities_to_assets':    'Liab_to_Assets',
    'current_ratio':            'Current_Ratio',
    'quick_ratio':              'Quick_Ratio',
    'interest_coverage':        'Interest_Coverage',
    'cash_return_to_assets':    'CFO_to_Assets',
    'cash_return_on_equity':    'CFO_to_Equity',
    'accrual_ratio_cf':         'CFO_to_Revenue',
    'cash_to_income_2':         'CFO_to_Operating_Income',
    'inventory_turnover':       'Inventory_Turnover',
    'days_of_sales_outstanding':'Days_Sales_Outstanding',
    'ev_ebitda':                'EV_EBITDA',
    'beta':                     'Beta',
    'dividend_yield':           'Dividend_Yield',
    'trailing_eps':             'EPS_TTM',
    'book_value_per_share_bvps':'BVPS',
}

# Growth metrics — KBS labels these differently (item_id is the metric being grown,
# values are the % growth). We only pick the ones we need.
_KBS_GROWTH_FIELDS = {
    'net_revenue':                              'Revenue_Growth_TTM',
    'profit_after_tax_for_shareholders_of_the_parent_company': 'NetProfit_Growth_TTM',
    'profit_before_tax':                        'PBT_Growth_TTM',
    'gross_profit':                             'GrossProfit_Growth_TTM',
    'owners_equity':                            'Equity_Growth_TTM',
    'liabilities':                              'Liabilities_Growth_TTM',
}


def _first_numeric(row, data_cols):
    """Return the first non-NaN numeric value from a row across data_cols."""
    for c in data_cols:
        v = row.get(c)
        if v is None:
            continue
        try:
            f = float(v)
            if pd.notna(f):
                return f
        except (TypeError, ValueError):
            continue
    return None


def _extract_kbs_ratio_row(ratio_df, item_id):
    """Find the latest value for a KBS ratio item_id."""
    rows = ratio_df[ratio_df['item_id'] == item_id]
    if rows.empty:
        return None
    data_cols = [c for c in ratio_df.columns if c not in ('item', 'item_id')]
    return _first_numeric(rows.iloc[0], data_cols)


def _kbs_values(record: dict) -> list:
    """Period values of one KBS record, in the order the API sends them."""
    keys = sorted((k for k in record if k.startswith('Value')), key=lambda k: int(k[5:]))
    return [record[k] for k in keys]


def _find_kbs_latest_column(provider, symbol: str):
    """
    Return (page, column) of the newest quarter in KBS quarterly reports, or None.

    KBS period headers do not describe their values (confirmed 2026-12-25), so
    the column is found by matching net profit against CafeF. KQKD and CSTC
    share one column order.
    """
    def fetch(page):
        return provider._fetch_financial_data(
            report_type='KQKD', period_type=2, page=page, page_size=4) or {}

    pages = {1: fetch(1), 2: fetch(2)}
    quarters = get_netprofit_series_cafef(symbol)['quarterly']
    anchors = [v for _, _, v in reversed(quarters[-2:]) if v]

    for anchor in anchors:
        for page, data in pages.items():
            for rows in data.get('Content', {}).values():
                for record in rows:
                    name = str(record.get('Name', ''))
                    # 'sau thuế' also covers brokers ('lợi nhuận kế toán sau thuế')
                    if 'sau thuế' not in name.lower() and 'LNST' not in name:
                        continue
                    for column, value in enumerate(_kbs_values(record)):
                        if value is not None and abs(value - anchor) <= abs(anchor) * 0.005:
                            return page, column
    if anchors:
        return None

    # CafeF has no profit for banks and some others. While KBS is broken, page 2
    # repeats one header and its first column is the newest quarter.
    heads = {(h.get('YearPeriod'), h.get('TermName')) for h in pages[2].get('Head', [])}
    return (2, 0) if len(heads) == 1 else (1, 0)


@retry
def _fetch_kbs_ratio(symbol: str):
    """
    Newest-quarter KBS ratios as a DataFrame with columns item_id and latest.
    Empty when the newest column cannot be identified, so no stale value is used.
    """
    fin = _Finance40(symbol=symbol, source='KBS', show_log=False)
    provider = getattr(fin, '_provider', None) or getattr(fin, 'provider', None) or fin
    found = _find_kbs_latest_column(provider, symbol)
    if found is None:
        logger.error(f'_fetch_kbs_ratio {symbol}: cannot identify the newest quarter',
                     ValueError('no KBS column matches CafeF net profit'))
        return pd.DataFrame()
    page, column = found
    data = provider._fetch_financial_data(
        report_type='CSTC', period_type=2, page=page, page_size=4) or {}

    rows, seen = [], {}
    for group, records in data.get('Content', {}).items():
        if 'Nhóm chỉ số' not in group:
            continue
        for record in records:
            name = (record.get('NameEn') or '').strip() or (record.get('Name') or '').strip()
            if not name:
                continue
            item_id = provider.field_handler.normalizer.normalize_field_name(name, preserve_hierarchy=True)
            seen[item_id] = seen.get(item_id, 0) + 1
            if seen[item_id] > 1:
                item_id = f'{item_id}_{seen[item_id]}'
            values = _kbs_values(record)
            rows.append({'item_id': item_id, 'latest': values[column] if column < len(values) else None})
    return pd.DataFrame(rows, columns=['item_id', 'latest'])


_NETPROFIT_HEADERS = {'User-Agent': 'Mozilla/5.0'}


_CAFEF_CHART_URL = 'https://cafef.vn/du-lieu/Ajax/PageNew/GetDataChart.ashx'


@retry
def _fetch_cafef_netprofit(symbol: str, report_type: str, total_row: int) -> list:
    """One CafeF net-profit series. report_type: 'NAM' (annual) or 'QUY' (quarterly)."""
    params = {
        'Type': 1, 'Symbol': symbol.lower(), 'TotalRow': total_row, 'EndDate': '',
        'TypeIndicator': 'LNSTTNDN', 'ReportType': report_type, 'Sort': 'DESC',
    }
    resp = requests.get(_CAFEF_CHART_URL, params=params,
                        headers=_NETPROFIT_HEADERS, timeout=10)
    resp.raise_for_status()
    payload = resp.json()
    return (payload.get('Data') or []) if payload.get('Success') else []


def get_netprofit_series_cafef(symbol: str) -> dict:
    """
    Recent net-profit-after-tax history from CafeF (public chart endpoint).

    Replaces the former KBS source: KBS returned values under the wrong period
    headers (confirmed 2026-12-25: its "2026-Q3" column held 2025-Q1 data).

    Returns {'annual': [(year, value), ...], 'quarterly': [(year, quarter, value), ...]}
    sorted ascending by period. A series is empty when its fetch fails.
    """
    result = {'annual': [], 'quarterly': []}
    for key, report_type, total_row in (('annual', 'NAM', 5), ('quarterly', 'QUY', 12)):
        try:
            records = _fetch_cafef_netprofit(symbol, report_type, total_row) or []
        except Exception as e:
            logger.error(f'get_netprofit_series_cafef {symbol} ({report_type}) failed', e)
            continue
        for rec in records:
            if rec.get('Value') is None:
                continue
            if key == 'annual':
                result[key].append((int(rec['Year']), float(rec['Value'])))
            else:
                result[key].append((int(rec['Year']), int(rec['Quater']), float(rec['Value'])))
        result[key].sort()
    return result


def get_company_fundamentals(symbol: str) -> dict:
    """
    Pull fundamental ratios from KBS (preferred) and Simplize summary (fallback /
    enrichment). Returns a flat dict ready to be turned into a CSV row.

    All values are Python floats or None.

    Sets out['_kbs_failed'] = True when KBS ratio couldn't be fetched after
    retries, so callers know this row is incomplete and shouldn't be cached
    as if it were a full success (transient timeouts should be retried on
    the next run, not silently frozen into the cache for CACHE_TTL_DAYS).
    """
    out = {'Company': symbol}

    # 1. KBS Finance.ratio — most ratios
    if _Finance40 is not None:
        try:
            ratio = _fetch_kbs_ratio(symbol)
            if ratio is not None and not ratio.empty:
                for kbs_id, col_name in _KBS_RATIO_FIELDS.items():
                    val = _extract_kbs_ratio_row(ratio, kbs_id)
                    out[col_name] = val
                for kbs_id, col_name in _KBS_GROWTH_FIELDS.items():
                    val = _extract_kbs_ratio_row(ratio, kbs_id)
                    out[col_name] = val
        except Exception as e:
            logger.error(f"get_company_fundamentals {symbol}: KBS ratio failed", e)
            out['_kbs_failed'] = True

    # 2. Simplize summary — quality scores + market cap + free float + recommend count
    try:
        s = _get_simplize_summary(symbol)
        # Valuation snapshots — useful for stocks not in companies_insight.csv
        # (i.e. extended universe but not in invested/extended dict)
        out['P_E_Snapshot']         = float(s.get('peRatio') or 0) or None
        out['P_B_Snapshot']         = float(s.get('pbRatio') or 0) or None
        out['Price_Snapshot']       = float(s.get('priceClose') or 0) or None
        out['Market_Cap']           = float(s.get('marketCap') or 0) or None
        out['Free_Float_Pct']       = float(s.get('freeFloatRate') or 0) or None
        out['Outstanding_Shares']   = float(s.get('outstandingSharesValue') or 0) or None
        out['Sector_Simplize']      = s.get('bcEconomicSectorName')
        out['Industry_Group']       = s.get('bcIndustryGroupCode')
        out['Recommendation_Count'] = int(s.get('noOfRecommendations') or 0)
        out['Quality_Score_SP']     = s.get('companyQuality')
        out['Financial_Health_SP']  = s.get('financialHealthPoint')
        out['Growth_Score_SP']      = s.get('growthPoint')
        out['Valuation_Score_SP']   = s.get('valuationPoint')
        out['Dividend_Score_SP']    = s.get('dividendPoint')
        out['Performance_Score_SP'] = s.get('passPerformancePoint')
        out['Risk_Level']           = s.get('overallRiskLevel')
        out['TA_Signal_1d']         = s.get('taSignal1d')
        # All percentage-style metrics stored in percent units (27 = 27%)
        # Simplize returns growth/ROE/yield as % already — no division needed.
        if not out.get('NetProfit_Growth_TTM'):
            out['NetProfit_Growth_TTM'] = s.get('netIncomeLtmGrowth')
        if not out.get('Revenue_Growth_TTM'):
            out['Revenue_Growth_TTM'] = s.get('revenueLtmGrowth')
        out['NetProfit_5Y_CAGR']  = s.get('netIncome5yGrowth')
        out['Revenue_5Y_CAGR']    = s.get('revenue5yGrowth')
        if not out.get('ROE_TTM'):
            out['ROE_TTM'] = s.get('roe')
        if not out.get('ROA_TTM'):
            out['ROA_TTM'] = s.get('roa')
        # KBS dividend_yield is unreliable (often 0.02 absolute) — prefer Simplize
        sp_div = s.get('dividendYieldCurrent')
        if sp_div is not None:
            out['Dividend_Yield'] = sp_div
        if not out.get('EV_EBITDA'):
            out['EV_EBITDA'] = s.get('evEbitdaRatio')
        if not out.get('Beta'):
            out['Beta'] = s.get('beta5y')
    except Exception as e:
        logger.error(f"get_company_fundamentals {symbol}: Simplize summary failed", e)

    return out


# VCI iq endpoint hangs intermittently (~1/3 of calls): fast (<1s) when it answers,
# otherwise silent until the read timeout. Fail fast (default is 30s) and retry.
_VCI_COMPANY_TIMEOUT = 5
_VCI_COMPANY_ATTEMPTS = 6
try:
    import functools as _functools
    import vnstock.explorer.vci.company as _vci_company_mod
    from vnstock.explorer.vci.company import Company as _VCICompany
    _vci_company_mod.send_request = _functools.partial(
        _vci_company_mod.send_request, timeout=_VCI_COMPANY_TIMEOUT)
except Exception:  # vnstock layout changed
    _VCICompany = None


def _fetch_overview_row(symbol: str):
    """Fetch VCI overview row with short timeout + backoff retry. Raises if all attempts fail."""
    last = None
    for i in range(_VCI_COMPANY_ATTEMPTS):
        try:
            # Raw explorer class: the vnstock.api adapter wraps tenacity (x3) which
            # would multiply with our own retry loop.
            co = _VCICompany(symbol=symbol, show_log=False)
            ov = co.overview()
            return None if ov is None or ov.empty else ov.iloc[0].to_dict()
        except Exception as e:
            last = e
            if i < _VCI_COMPANY_ATTEMPTS - 1:
                time.sleep(min(2 ** i, 3) + random.random())
    raise last


def get_company_overview(symbol: str) -> dict:
    """
    VN-specific market data from VCI Company.overview:
      market_cap, foreign room, liquidity, sector, free float, target price.

    Retries internally (short timeout). If all attempts fail, sets
    out['_overview_failed'] = True so callers don't cache the empty row.
    """
    out = {'Company': symbol}
    if _VCICompany is None:
        return out
    try:
        row = _fetch_overview_row(symbol)
        if row is None:
            return out

        out['Market_Cap_VCI']          = row.get('market_cap')
        out['Issue_Share']             = row.get('issue_share')
        out['Sector_VCI']              = row.get('sector')
        out['ICB_Code_L2']             = row.get('icb_code_lv2')
        out['ICB_Code_L4']             = row.get('icb_code_lv4')
        out['Foreign_Pct']             = row.get('foreigner_percentage')
        out['Foreign_Max_Pct']         = row.get('maximum_foreign_percentage')
        out['State_Pct']               = row.get('state_percentage')
        out['Free_Float_VCI']          = row.get('free_float_percentage')
        out['Avg_Match_Value_1M_VND']  = row.get('average_match_value1_month')
        out['Avg_Match_Vol_1M']        = row.get('average_match_volume1_month')
        out['Highest_1Y']              = row.get('highest_price1_year')
        out['Lowest_1Y']               = row.get('lowest_price1_year')
        out['Target_Price_VCI']        = row.get('target_price')
        out['Rating_VCI']              = row.get('rating')
        out['Upside_VCI']              = row.get('upside_to_target_percent')
        out['Dividend_Per_Share']      = row.get('dividend_per_share_tsr')
        out['Listing_Date']            = row.get('listing_date')
        out['Is_Bank']                 = row.get('is_bank')
        # Foreign room remaining = max - current (negative means already over)
        max_pct = row.get('maximum_foreign_percentage')
        cur_pct = row.get('foreigner_percentage')
        if max_pct is not None and cur_pct is not None:
            try:
                out['Foreign_Room_Remaining_Pct'] = float(max_pct) - float(cur_pct)
            except (TypeError, ValueError):
                out['Foreign_Room_Remaining_Pct'] = None
    except Exception as e:
        logger.error(f"get_company_overview {symbol}: failed", e)
        out['_overview_failed'] = True
    return out


def get_foreign_ownership_pct(symbol: str) -> float:
    """Current foreign ownership % (tỷ lệ sở hữu khối ngoại), from VCI Company.overview."""
    val = get_company_overview(symbol).get('Foreign_Pct')
    return float(val) if val is not None else 0.0


# ─────────────────────────────────────────────────────────────────────────────
# Phase 4 helper: list all CTCK reports for a symbol from Simplize
# (used to extract Buy/Hold/Sell counts and target ranges)
# ─────────────────────────────────────────────────────────────────────────────

@retry
def get_recommendation_consensus(symbol: str, lookback_days: int = 365) -> dict:
    """Aggregate Buy/Hold/Sell counts and target price stats from CTCK reports."""
    out = {
        'Buy_Count': 0, 'Hold_Count': 0, 'Sell_Count': 0,
        'Target_Price_Avg': 0.0, 'Target_Price_High': 0.0, 'Target_Price_Low': 0.0,
        'Latest_Report_Date': '',
    }
    try:
        params = {"ticker": symbol, "isWl": "false", "page": 0, "size": 30}
        resp = requests.get(SIMPLIZE_URL, params=params, proxies=_get_proxies(), timeout=15)
        if resp.status_code != 200:
            return out
        data = resp.json().get('data') or []
        cur = date.today()
        targets = []
        latest = None
        for row in data:
            issue_str = row.get('issueDate')
            if not issue_str:
                continue
            try:
                issue = datetime.datetime.strptime(issue_str, "%d/%m/%Y").date()
            except ValueError:
                continue
            if (cur - issue).days > lookback_days:
                continue
            if latest is None or issue > latest:
                latest = issue
            rec = (row.get('recommend') or '').upper()
            if 'BUY' in rec or 'MUA' in rec or 'OUTPERFORM' in rec or 'O-PF' in rec:
                out['Buy_Count'] += 1
            elif 'SELL' in rec or 'BAN' in rec or 'BÁN' in rec or 'UNDERPERFORM' in rec:
                out['Sell_Count'] += 1
            else:
                out['Hold_Count'] += 1
            tp = row.get('targetPrice')
            if tp:
                try:
                    targets.append(float(tp))
                except (TypeError, ValueError):
                    pass
        if targets:
            out['Target_Price_Avg']  = round(sum(targets) / len(targets), 2)
            out['Target_Price_High'] = round(max(targets), 2)
            out['Target_Price_Low']  = round(min(targets), 2)
        if latest:
            out['Latest_Report_Date'] = latest.isoformat()
    except Exception as e:
        logger.error(f"get_recommendation_consensus {symbol}: failed", e)
    return out
