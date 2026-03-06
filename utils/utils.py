from typing import Dict, Optional

import pandas as pd
from fake_useragent import UserAgent

from attribute_finder.constant import *

# copy from vnstock3 
def as_df(history_data: Dict, interval: str, floating: Optional[int] = 2) -> pd.DataFrame:
    if not history_data:
        raise ValueError("Input data is empty or not provided.")

    columns_of_interest = {key: OHLC_MAP[key] for key in OHLC_MAP.keys() & history_data.keys()}
    df = pd.DataFrame(history_data)[columns_of_interest.keys()].rename(columns=OHLC_MAP)
    df = df[['time', 'open', 'high', 'low', 'close', 'volume']]

    df['time'] = pd.to_datetime(df['time'].astype(int), unit='s').dt.tz_localize('UTC')
    df['time'] = df['time'].dt.tz_convert('Asia/Ho_Chi_Minh')

    df[["open", "high", "low", "close"]] = df[["open", "high", "low", "close"]].round(floating)

    if interval not in ["1m", "1H", "1D"]:
        df = df.set_index('time').resample(RESAMPLE_MAP[interval]).agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum'
        }).reset_index()

    for col, dtype in OHLC_DTYPE.items():
        if dtype == "datetime64[ns]":
            df[col] = df[col].dt.tz_localize(None)
            if interval == "1D":
                df[col] = df[col].dt.date
        df[col] = df[col].astype(dtype)

    return df

def get_header():
    ua = UserAgent(fallback='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36')
    headers = DEFAULT_HEADERS.copy()
    headers['User-Agent'] = ua.chrome
    headers.update(HEADERS_MAPPING_SOURCE.get('VCI', {}))
    return headers
