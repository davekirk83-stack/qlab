"""Complete 5-minute US Tech 100 bars for research (doc 361, 6 Dec 2026).
data_nq_cache/nq_5m_20*.csv.gz and nq_5m.csv lack about 12% of bars every year (3 or so hours of evening/overnight on ~215 days a year; almost nothing in
New York cash hours). Research confined to cash hours is unaffected; ALL-SESSION research must use this loader instead. Bars are built from the Dukascopy
1-minute series (main file + fill file; the fill file was checked against true CME futures, Apr-Nov 2026: bar-move correlation 0.992).
Prices are the 1-minute series' own (bid side), i.e. about 1.36 points below the old 5-minute files, which were mid prices."""
import glob, pandas as pd
def minutes(sym="USATECHIDXUSD"):
    fs = sorted(set(glob.glob(f"data_dukas/{sym}_*1m.csv.gz")) | set(glob.glob(f"data_dukas/{sym}_1m.csv.gz")))
    m = pd.concat([pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"], parse_dates=["ts"]) for f in fs]).drop_duplicates("ts").set_index("ts").sort_index(); m.index = pd.to_datetime(m.index, utc=True); return m
def bars5(m=None, start=None, end=None):
    m = minutes() if m is None else m; b = m.resample("5min", label="left", closed="left").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna(); b["vol"] = 1.0; b["delta"] = 0.0
    if start: b = b[b.index >= start]
    if end: b = b[b.index <= end]
    return b
