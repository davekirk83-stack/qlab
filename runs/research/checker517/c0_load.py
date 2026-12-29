# checker 517: own loader. 1-minute Dukascopy -> 1-hour bars, cached as pickle (deleted at the end).
import glob, sys, pandas as pd
SYM = {"NQ": "USATECHIDXUSD", "US500": "USA500IDXUSD", "WALLST": "USA30IDXUSD", "DAX": "DEUIDXEUR"}
OUT = "runs/research/checker517"
for k, s in SYM.items():
    fs = sorted(set(glob.glob(f"data_dukas/{s}_*1m.csv.gz") + glob.glob(f"data_dukas/{s}_1m.csv.gz")))
    parts = [pd.read_csv(f, usecols=["ts", "open", "high", "low", "close"]) for f in fs]
    m = pd.concat(parts); m["ts"] = pd.to_datetime(m.ts, utc=True); m = m.drop_duplicates("ts").set_index("ts").sort_index()
    h = pd.DataFrame({"open": m.open.resample("1h").first(), "high": m.high.resample("1h").max(), "low": m.low.resample("1h").min(), "close": m.close.resample("1h").last()}).dropna()
    h.to_pickle(f"{OUT}/h1_{k}.pkl")
    wk = (h.index.dayofweek >= 5).mean()
    print(k, len(fs), "files", h.index[0], h.index[-1], len(h), "1h bars; share on Sat/Sun %.3f" % wk, "minute rows", len(m), flush=True)
