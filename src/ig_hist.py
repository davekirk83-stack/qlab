"""IG historical prices with the resolution actually sent.
2 Dec 2026: trading_ig's fetch_historical_prices_by_epic only puts `resolution` in the request when the client was built with
return_dataframe=True. Ours are built with return_dataframe=False, so every history call got IG's default 1-MINUTE bars whatever we asked
for ("5Min", "D"): the overnight engine had no 200-day mean (skipped 1 Dec), the 5-min caches filled with 1-min rows, live noise momentum
missed two decisions (14:30, 15:00 NY on 1 Dec, "too few history points") and the gold London job built its Asian range from 80 minutes.
This calls IG's v3 /prices endpoint directly with the converted resolution and returns the raw price dicts, like the library did."""
import time


def fetch_prices(ig, epic, res, n, pagesize=0):
    from trading_ig.utils import conv_resol
    params = {"resolution": conv_resol(res), "max": int(n), "pageSize": pagesize}
    prices, page = [], 1
    while True:
        params["pageNumber"] = page
        data = ig.parse_response(ig._req("read", f"/prices/{epic}", params, None, "3").text)
        prices.extend(data.get("prices", []))
        pd_ = (data.get("metadata") or {}).get("pageData") or {}
        if not pd_ or pd_.get("totalPages", 0) in (0, pd_.get("pageNumber")): break
        page += 1; time.sleep(1)
    return prices


def clean_and_check(name, df, step_min=5, min_sessions=15, log=print):
    """2 Dec (DK: 'total shambles'): every session checks its own inputs before it trades.
    1) drops rows off the step grid (e.g. 1-min bars mixed into 5-min history); 2) checks there are no duplicate stamps and that the
    last `min_sessions` weekdays each hold at least 60% of a normal day's bars, and that there are no zero/negative or 5x-ATR spike prices.
    Returns (clean_df, problems). The caller refuses to trade a market with problems."""
    import pandas as pd, numpy as np
    probs = []
    if df is None or not len(df): return df, ["no bars"]
    idx = pd.DatetimeIndex(df.index)
    off = (idx.minute % step_min != 0) | (idx.second != 0)
    if off.any(): log(f"INPUT CHECK {name}: dropped {int(off.sum())} off-grid rows (not {step_min}-min bars)"); df = df[~off]
    df = df[~df.index.duplicated(keep="last")].sort_index()
    px = df[["open", "high", "low", "close"]].astype(float)
    if (px <= 0).any().any() or px.isna().any().any(): probs.append("zero/NaN prices")
    if ((px.high < px.low) | (px.close > px.high + 1e-9) | (px.close < px.low - 1e-9)).any(): probs.append("bars with close outside high-low")
    rng = (px.high - px.low); atr = rng.rolling(50, min_periods=20).median()
    if (rng.tail(500) > 25 * atr.tail(500)).sum() > 2: probs.append("several bars over 25x the median range")
    days = pd.Series(1, index=df.index).groupby(df.index.tz_convert("UTC").date).size()
    days = days[[pd.Timestamp(d).weekday() < 5 for d in days.index]]
    full = days.quantile(0.9) if len(days) else 0
    good = (days.iloc[:-1] >= 0.6 * full).sum() if len(days) > 1 else 0
    if min_sessions and (good < min(min_sessions, max(len(days) - 1, 0)) or good < 5): probs.append(f"only {good} complete weekdays of history (want {min_sessions})")
    for p in probs: log(f"INPUT CHECK {name}: FAILED - {p}")
    if not probs: log(f"INPUT CHECK {name}: ok - {len(df)} {step_min}-min bars, {good} complete weekdays, last {df.index[-1]}")
    return df, probs
