import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date

import numpy as np
import pandas as pd
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from attribute_finder.resources import (
    _apply_proxy_for_vnstock,
    get_accumulation_breakout,
    get_company_p,
    get_foreign_ownership_pct,
    get_price_momentum,
    get_recommend_price,
)

company_file_name = os.path.join(os.path.dirname(__file__),  'companies.json')
company_insight_file_name = os.path.join(os.path.dirname(__file__), '..', 'data', 'companies_insight.csv')
CACHE_DIR = os.path.join(os.path.dirname(__file__), 'data', '.cache')

FETCH_MAX_WORKERS = 4
FETCH_DELAY_SECONDS = 0


class RateLimitError(Exception):
    """Raised when API returns 429 Too Many Requests (often daily/hourly limit)."""
    pass


def main():
    print('Hello, World!')
    # update each 3 month
    # store_company_list()

    # update each week
    store_company_insight()



def _cache_path(symbol: str) -> str:
    return os.path.join(CACHE_DIR, f'{symbol}_{date.today().isoformat()}.json')


def _load_cached(symbol: str) -> dict | None:
    path = _cache_path(symbol)
    if os.path.exists(path):
        try:
            with open(path, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, ValueError):
            os.remove(path)
    return None


class _NumpyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, np.integer):
            return int(obj)
        if isinstance(obj, np.floating):
            return float(obj)
        if isinstance(obj, np.bool_):
            return bool(obj)
        return super().default(obj)


def _save_cache(symbol: str, row: dict):
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = _cache_path(symbol)
    tmp = path + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(row, f, cls=_NumpyEncoder)
    os.replace(tmp, path)


def _fetch_one_company(c: str, invested_company: dict) -> dict | None:
    """Fetch insight for one company. Returns row dict or None on error."""
    try:
        time.sleep(FETCH_DELAY_SECONDS)
        pe, pb, price, delta_ma_200, price_df = get_company_p(c)
        recommend = round(get_recommend_price(c, price), 2)
        predict = round((recommend - price) / price, 4)
        return_1m, return_3m, return_6m, rsi_14, return_1w = get_price_momentum(c, price_df=price_df)
        breakout_score, consol_days, vol_ratio = get_accumulation_breakout(
            c, price_df=price_df, delta_ma200=delta_ma_200)
        foreign_pct = get_foreign_ownership_pct(c)
        return {
            'Company': c,
            'P/E': round(pe, 2),
            'P/B': round(pb, 2),
            'Fund': invested_company.get(c, 0),
            'Analysis': recommend,
            'Current Price': price,
            'Return 1W': round(return_1w, 4),
            'Return 1M': round(return_1m, 4),
            'Delta MA 200': round(delta_ma_200, 4),
            'Predict Upside': predict,
            'Return 3M': round(return_3m, 4),
            'Return 6M': round(return_6m, 4),
            'Foreign Own %': round(foreign_pct, 4),
            'RSI 14': round(rsi_14, 2),
            'Breakout': breakout_score,
            'Consolidation Days': consol_days,
            'Volume Ratio': vol_ratio,
        }
    except Exception as e:
        if '429' in str(e) or 'too many requests' in str(e).lower():
            raise RateLimitError(
                'API rate limit (429) hit. Try again later (e.g. tomorrow).'
            ) from e
        print('Error:', c, e)
        return None


# store company insight to csv file: companies_insight.csv
def store_company_insight():
    _apply_proxy_for_vnstock()
    with open(company_file_name, 'r') as f:
        data = json.load(f)
        invested_company: dict = data['invested_company']
        extended_company = data['extended_company']
    merge_company = sorted(set(invested_company) | set(extended_company))

    rows = []
    to_fetch = []
    for c in merge_company:
        cached = _load_cached(c)
        if cached is not None:
            rows.append(cached)
        else:
            to_fetch.append(c)

    if rows:
        print(f'Loaded {len(rows)} companies from cache, fetching {len(to_fetch)} remaining')

    rate_limited = False
    failed_company = []
    try:
        with ThreadPoolExecutor(max_workers=FETCH_MAX_WORKERS) as executor:
            futures = {executor.submit(_fetch_one_company, c, invested_company): c for c in to_fetch}
            for future in as_completed(futures):
                c = futures[future]
                try:
                    row = future.result()
                    if row is not None:
                        _save_cache(c, row)
                        rows.append(row)
                    else:
                        failed_company.append(c)
                except RateLimitError:
                    for f in futures:
                        f.cancel()
                    rate_limited = True
                    break
                except Exception as e:
                    print('Error:', c, e)
                    failed_company.append(c)
    except RateLimitError:
        rate_limited = True

    if rate_limited:
        print(f'\n⚠️  Rate limit (429) hit. {len(rows)} companies cached. Rerun to resume.')
    if failed_company:
        print(f'\n⚠️  {len(failed_company)} companies failed to fetch and are missing from the output: '
              f'{sorted(failed_company)}')

    rows.sort(key=lambda r: r['Company'])
    df = pd.DataFrame(rows)
    if df.empty:
        print('No data collected.')
        return
    df = df[[
        'Company', 'P/E', 'P/B', 'Fund', 'Analysis', 'Current Price',
        'Return 1W', 'Return 1M', 'Delta MA 200', 'Predict Upside',
        'Foreign Own %', 'RSI 14', 'Breakout', 'Consolidation Days', 'Volume Ratio',
        'Return 3M', 'Return 6M',
    ]]
    df.to_csv(company_insight_file_name, index=False)
    print(f'Saved {len(df)} companies to {company_insight_file_name}')

if __name__ == '__main__':
	main()