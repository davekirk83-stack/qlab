"""Doc 474: free CME volume for the US Tech 100 future - Yahoo's NQ=F 5-minute bars (about the last 60 days; delayed quotes, so research only).
Appends to data_nq_cache/nq_yf_5m.csv.gz (ts UTC, open, high, low, close, vol). Also the 1-minute bars Yahoo still holds (about 7 days), same folder.
Data only. No trading, no secrets."""
import os, pandas as pd, yfinance as yf
def pull(interval, period, path):
    d = yf.download("NQ=F", interval=interval, period=period, auto_adjust=False, progress=False, prepost=True)
    if d is None or d.empty: print(interval, "nothing returned"); return
    if isinstance(d.columns, pd.MultiIndex): d.columns = d.columns.get_level_values(0)
    d = d.rename(columns=str.lower)[["open", "high", "low", "close", "volume"]].rename(columns={"volume": "vol"}); d.index = pd.to_datetime(d.index, utc=True); d.index.name = "ts"
    if os.path.exists(path):
        o = pd.read_csv(path, index_col=0, parse_dates=True); o.index = pd.to_datetime(o.index, utc=True); d = pd.concat([o[~o.index.isin(d.index)], d]).sort_index()
    import datetime as _dt; now = pd.Timestamp(_dt.datetime.now(_dt.timezone.utc))
    open("data_nq_cache/nq_yf_lag.txt", "a").write(f"{now.isoformat(timespec='seconds')} {interval} last bar starts {d.index[-1].isoformat()} lag_minutes {(now - d.index[-1]).total_seconds() / 60:.1f} last_vol {d.vol.iloc[-1]}\n")   # how late Yahoo's volume is, measured in market hours (doc 474)
    d.to_csv(path); print(interval, len(d), "bars", d.index[0], "to", d.index[-1], "| zero-volume bars", int((d.vol == 0).sum()))
pull("5m", "60d", "data_nq_cache/nq_yf_5m.csv.gz"); pull("1m", "7d", "data_nq_cache/nq_yf_1m.csv.gz")
