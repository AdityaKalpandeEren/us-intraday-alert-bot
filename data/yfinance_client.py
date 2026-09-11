import pandas as pd
import yfinance as yf
from datetime import datetime
from zoneinfo import ZoneInfo

import config

MARKET_TZ = ZoneInfo(config.MARKET_TIMEZONE)


def get_intraday_candles(symbol: str, interval_minutes: int) -> pd.DataFrame:
    """Fetch today's intraday candles for one symbol via Yahoo Finance.

    Works for US stocks (AAPL, MSFT), indices (^GSPC, ^IXIC, ^DJI, ^VIX),
    and futures continuous contracts (ES=F, NQ=F, YM=F, CL=F, GC=F, SI=F).
    No API key required. Yahoo's intraday history is limited to the last
    60 days for 5m/15m bars (1m bars only cover the last 7 days) -
    period="5d" is fetched for enough candles to warm up EMA/avg-volume
    early in the session, but the result is filtered down to just
    today (pre-market + regular + after-hours, since prepost=True) -
    VWAP and avg-volume need to reset every session, not accumulate
    across the whole 5-day lookback window.
    """
    interval = f"{interval_minutes}m"
    ticker = yf.Ticker(symbol)
    df = ticker.history(period="5d", interval=interval, auto_adjust=False, prepost=True)

    if df is None or df.empty:
        raise ValueError(
            f"No data returned for '{symbol}'. Check the ticker: NASDAQ/NYSE "
            f"stocks as-is (AAPL, MSFT, NVDA), indices with a caret prefix "
            f"(^GSPC, ^IXIC, ^DJI), futures continuous contracts with '=F' "
            f"(ES=F, NQ=F, CL=F, GC=F). Also possible: outside market hours "
            f"Yahoo sometimes returns nothing at all rather than yesterday's data."
        )

    df = df.reset_index()
    time_col = "Datetime" if "Datetime" in df.columns else "Date"
    df = df.rename(columns={
        time_col: "timestamp",
        "Open": "open",
        "High": "high",
        "Low": "low",
        "Close": "close",
        "Volume": "volume",
    })

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    if df["timestamp"].dt.tz is None:
        df["timestamp"] = df["timestamp"].dt.tz_localize(MARKET_TZ)
    else:
        df["timestamp"] = df["timestamp"].dt.tz_convert(MARKET_TZ)

    today = datetime.now(MARKET_TZ).date()
    df = df[df["timestamp"].dt.date == today].reset_index(drop=True)

    df = df.sort_values("timestamp").reset_index(drop=True)
    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = pd.to_numeric(df[col])
    return df[["timestamp", "open", "high", "low", "close", "volume"]]
