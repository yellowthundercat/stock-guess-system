import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from attribute_finder.resources import (
    _apply_proxy_for_vnstock,
    get_accumulation_breakout,
    get_company_list,
    get_company_p,
    get_invested_companies,
    get_price_momentum,
    get_recommend_price,
)
from vnstock import Vnstock

company_file_name = os.path.join(os.path.dirname(__file__),  'companies.json')
company_insight_file_name = os.path.join(os.path.dirname(__file__), 'data', 'companies_insight.csv')

# Limit concurrency to avoid 429 rate limits from VCI/Simplize
FETCH_MAX_WORKERS = 1
FETCH_DELAY_SECONDS = 0.5  # delay before each company to spread requests


class RateLimitError(Exception):
    """Raised when API returns 429 Too Many Requests (often daily/hourly limit)."""
    pass


def main():
    print('Hello, World!')
    # update each 3 month
    # store_company_list()

    # update each week
    store_company_insight()


# store company list to json file: companies.json
def store_company_list():
    with open(company_file_name, 'r') as f:
        data = json.load(f)
        old_all_company = data['all_company']
        old_invested_company = data['invested_company']
        old_extended_company = data['extended_company']
    
    invested_company = get_invested_companies()
    all_company = get_company_list(min_equity=1000, min_volume=0.5)

    extended_company = []
    for c in all_company:
        if c not in invested_company:
            predict = get_recommend_price(c)    
            if predict > 0:
                extended_company.append(c)

    new_invested_company = [c for c in invested_company.keys() if c not in old_invested_company]
    new_all_company = [c for c in all_company if c not in old_all_company]
    new_extended_company = [c for c in extended_company if c not in old_extended_company]
    removed_invested_company = [c for c in old_invested_company.keys() if c not in invested_company]
    removed_all_company = [c for c in old_all_company if c not in all_company]
    removed_extended_company = [c for c in old_extended_company if c not in extended_company]
    if new_invested_company:
        print('New invested company:', new_invested_company)
    if new_all_company:
        print('New all company:', new_all_company)
    if new_extended_company:
        print('New extended company:', new_extended_company)
    if removed_invested_company:
        print('Removed invested company:', removed_invested_company)
    if removed_all_company:
        print('Removed all company:', removed_all_company)
    if removed_extended_company:
        print('Removed extended company:', removed_extended_company)

    with open(company_file_name, 'w') as f:
        json.dump({
            'all_company': all_company,
            'invested_company': invested_company,
            'extended_company': extended_company
        }, f)

def _fetch_one_company(c: str, invested_company: dict) -> dict | None:
    """Fetch insight for one company (runs in thread). Returns row dict or None on error."""
    try:
        time.sleep(FETCH_DELAY_SECONDS)  # throttle to reduce 429 rate limits
        api = Vnstock().stock(symbol=c, source='VCI')
        current_pe, current_pb, avg_pe, avg_pb, price, lowest_week, lowest_month, delta_ma_200, price_df = get_company_p(c, api=api)
        recommend = round(get_recommend_price(c, price), 2)
        predict = round((recommend - price) / price, 4)
        return_1m, return_3m, return_6m, rsi_14, return_1w = get_price_momentum(c, price_df=price_df)
        is_breakout, consol_days, vol_ratio = get_accumulation_breakout(c, price_df=price_df)
        return {
            'Company': c,
            'P/E': round(current_pe, 2),
            'AVG P/E': round(avg_pe, 2),
            'P/B': round(current_pb, 2),
            'AVG P/B': round(avg_pb, 2),
            'Fund': invested_company.get(c, 0),
            'Analysis': recommend,
            'Current Price': price,
            'Lowest Weekly Change': round((price - lowest_week) / lowest_week, 4),
            'Lowest Monthly Change': round((price - lowest_month) / lowest_month, 4),
            'Delta MA 200': round(delta_ma_200, 4),
            'Predict Upside': predict,
            'Return 1W': round(return_1w, 4),
            'Return 1M': round(return_1m, 4),
            'Return 3M': round(return_3m, 4),
            'Return 6M': round(return_6m, 4),
            'RSI 14': round(rsi_14, 2),
            'Breakout': is_breakout,
            'Consolidation Days': consol_days,
            'Volume Ratio': vol_ratio,
        }
    except Exception as e:
        if '429' in str(e) or 'too many requests' in str(e).lower():
            raise RateLimitError(
                'API rate limit (429) hit. VCI/Simplize may use a daily or hourly limit. Try again later (e.g. tomorrow).'
            ) from e
        print('Error:', c, e)
        return None


# store company insight to csv file: companies_insight.csv
def store_company_insight():
    _apply_proxy_for_vnstock()  # so Vnstock() and requests use proxy (rate-limit bypass)
    with open(company_file_name, 'r') as f:
        data = json.load(f)
        invested_company: dict = data['invested_company']
        extended_company = data['extended_company']
    merge_company = sorted(set(invested_company) | set(extended_company))
    rows = []
    try:
        with ThreadPoolExecutor(max_workers=FETCH_MAX_WORKERS) as executor:
            futures = {executor.submit(_fetch_one_company, c, invested_company): c for c in merge_company}
            for future in as_completed(futures):
                c = futures[future]
                try:
                    row = future.result()
                    if row is not None:
                        rows.append(row)
                except RateLimitError:
                    for f in futures:
                        f.cancel()
                    print('\n⚠️  Rate limit (429) hit. Try again later (e.g. tomorrow).')
                    return
                except Exception as e:
                    print('Error:', c, e)
    except RateLimitError:
        print('\n⚠️  Rate limit (429) hit. Try again later (e.g. tomorrow).')
        return
    # Keep order by company name for stable output
    rows.sort(key=lambda r: r['Company'])
    df = pd.DataFrame(rows)
    if df.empty:
        print('No data collected.')
        return
    df = df[[
        'Company', 'P/E', 'AVG P/E', 'P/B', 'AVG P/B', 'Fund', 'Analysis', 'Current Price',
        'Lowest Weekly Change', 'Lowest Monthly Change', 'Delta MA 200', 'Predict Upside',
        'Return 1W', 'Return 1M', 'Return 3M', 'Return 6M', 'RSI 14',
        'Breakout', 'Consolidation Days', 'Volume Ratio',
    ]]
    df.to_csv(company_insight_file_name, index=False)

if __name__ == '__main__':
	main()