import datetime
import json
import os
import random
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


def _get_simplize_summary(symbol: str) -> dict:
    if symbol in _simplize_summary_cache:
        return _simplize_summary_cache[symbol]
    resp = requests.get(
        f"{SIMPLIZE_SUMMARY_URL}/{symbol}",
        headers=_SIMPLIZE_HEADERS,
        proxies=_get_proxies(),
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json().get('data') or {}
    _simplize_summary_cache[symbol] = data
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
    
@retry
def get_company_list(min_equity: float, min_volume: float) -> list[str]:
    result = []
    api = _get_kbs_stock_api()
    companies = api.listing.all_symbols()
    for _, row in companies.iterrows():
        symbol = row['symbol']
        try:
            equity = get_company_equity(symbol)
            if equity < min_equity:
                continue
            average_volume = get_company_average_volume(symbol)
            if average_volume < min_volume:
                continue
        except Exception as e:
            logger.error(f"cannot load company {symbol} ", e)
            continue
        print(symbol, equity, average_volume)
            
        result.append(symbol)

    return result

# by fund and vn100
@retry
def get_invested_companies() -> dict[str, int]:
    fund = Fund()
    result = dict()

    try:
        api = _get_kbs_stock_api()
        companies = list(api.listing.symbols_by_group('VN100'))
        for c in companies:
            result[c] = 1
    except Exception as e:
        logger.error("get_invested_companies: VN100 load failed, skipping", e)

    funds = fund.listing('STOCK')
    fund_col = 'short_name' if hasattr(funds, 'columns') and 'short_name' in funds.columns else (funds.columns[0] if hasattr(funds, 'columns') else None)
    if fund_col is None:
        return result
    for f in funds[fund_col]:
        try:
            top_companies = fund.details.top_holding(f)
        except Exception as e:
            logger.error(f"get_invested_companies: skip fund {f}", e)
            continue
        if 'stock_code' not in top_companies.columns:
            continue
        for c in top_companies['stock_code']:
            result[c] = result.get(c, 0) + 1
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


# Returns (pe, pb, price, lowest_week, lowest_month, delta_ma_200, price_df).
# P/E and P/B come from Simplize; price from KBS price board.
# price_df is 10 months of daily data for reuse by get_price_momentum / get_accumulation_breakout.
@retry
def get_company_p(symbol: str) -> tuple[float, float, float, float, float, float, pd.DataFrame]:
    current_date = pd.Timestamp.today().normalize()
    start_date = current_date - relativedelta(months=10)
    price_df = manual_load_quote(symbol, start_date.to_pydatetime(), current_date.to_pydatetime(), '1D')

    # P/E and P/B from Simplize
    pe, pb = 0.0, 0.0
    try:
        resp = requests.get(
            f"{SIMPLIZE_SUMMARY_URL}/{symbol}",
            headers=_SIMPLIZE_HEADERS,
            proxies=_get_proxies(),
            timeout=10,
        )
        if resp.status_code == 200:
            data = resp.json().get('data', {})
            pe = float(data.get('peRatio') or 0)
            pb = float(data.get('pbRatio') or 0)
    except Exception as e:
        logger.error(f"get_company_p {symbol}: Simplize PE/PB fetch failed: {e}")

    # Price from KBS price board (IIS endpoint — still working)
    _api = Vnstock().stock(symbol=symbol, source='KBS')
    _api.update_symbol(symbol)
    board = _api.trading.price_board(symbols_list=[symbol])
    price = _get_price_from_board(board, 'KBS')

    lowest_week = price_df.tail(5).min()[CLOSE]
    lowest_month = price_df.tail(20).min()[CLOSE]
    ma_200 = price_df.mean()[CLOSE]
    delta_ma_200 = (price - ma_200) / ma_200

    return pe, pb, price, lowest_week, lowest_month, delta_ma_200, price_df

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
def get_accumulation_breakout(symbol: str, price_df: pd.DataFrame = None) -> tuple[bool, int, float]:
    """
    Detects accumulation-then-breakout pattern.
    Returns (is_breakout, consolidation_days, volume_ratio).

    Logic:
      1. Find the longest recent consolidation window (price range <15%)
      2. Check if current price broke above that range's high
      3. Confirm with volume surge (recent avg > 1.5x the consolidation avg)
    """
    if price_df is None or price_df.empty:
        current_date = pd.Timestamp.today().normalize()
        start_date = current_date - relativedelta(months=7)
        price_df = manual_load_quote(symbol, start_date.to_pydatetime(), current_date.to_pydatetime(), '1D')

    if price_df.empty or len(price_df) < 60:
        return False, 0, 0.0

    closes = price_df[CLOSE]
    highs = price_df[HIGH]
    volumes = price_df[VOLUME]
    current_price = closes.iloc[-1]

    pre_breakout = closes.iloc[:-5]
    best_consol_days = 0
    best_consol_end = -1
    range_threshold = 0.15
    drift_threshold = 0.05  # net move must be <5% to count as truly flat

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

    if best_consol_days < 30:
        return False, 0, 0.0

    consol_start = best_consol_end - best_consol_days + 1
    consol_high = highs.iloc[consol_start:best_consol_end + 1].max()
    broke_above = current_price > consol_high

    # Recency: consolidation must have ended within the last 10 trading days.
    # A breakout from weeks ago is stale — the easy entry has passed.
    days_since_end = len(closes) - 5 - best_consol_end
    is_recent = days_since_end <= 15

    # Proximity: price shouldn't have run away from the breakout level (>10%).
    # If it already moved far above, you're chasing, not catching a breakout.
    price_above_consol = (current_price - consol_high) / consol_high if consol_high > 0 else 0
    is_near = price_above_consol < 0.10

    consol_avg_vol = volumes.iloc[consol_start:best_consol_end + 1].mean()
    recent_avg_vol = volumes.iloc[-5:].mean()
    volume_ratio = recent_avg_vol / consol_avg_vol if consol_avg_vol > 0 else 0.0

    is_breakout = broke_above and volume_ratio > 1.5 and is_recent and is_near

    return is_breakout, best_consol_days, round(volume_ratio, 2)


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
