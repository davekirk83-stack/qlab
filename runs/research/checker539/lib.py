import numpy as np, pandas as pd, glob, os, sys
sys.dont_write_bytecode = True
ROOT = "/home/claude/qlab/"; HERE = ROOT + "runs/research/checker539/"; CACHE = HERE + "cache/"
SYM = {"Gold": "XAUUSD", "Brent": "BRENTCMDUSD", "US crude": "LIGHTCMDUSD", "US 500": "USA500IDXUSD", "US Tech 100": "USATECHIDXUSD", "Germany 40": "DEUIDXEUR", "Dollar-yen": "USDJPY", "Dollar-franc": "USDCHF"}
EXP = {"Gold": 1, "Brent": 1, "US crude": 1, "US 500": -1, "US Tech 100": -1, "Germany 40": -1, "Dollar-yen": -1, "Dollar-franc": -1}
COST = {"Gold": 1.0, "Brent": 2.0, "US crude": 2.0, "US 500": .87, "US Tech 100": .87, "Germany 40": .87, "Dollar-yen": .5, "Dollar-franc": .5}
def load(name):
    """returns t (epoch s, int64), o,h,l,c float arrays"""
    f = CACHE + SYM[name] + ".npz"
    if os.path.exists(f):
        z = np.load(f); return z["t"], z["o"], z["h"], z["l"], z["c"]
    os.makedirs(CACHE, exist_ok=True)
    x = pd.concat([pd.read_csv(g, usecols=["ts", "open", "high", "low", "close"]) for g in sorted(glob.glob(ROOT + f"data_dukas/{SYM[name]}_*1m.csv.gz"))])
    x["ts"] = pd.to_datetime(x.ts); x = x.drop_duplicates("ts").sort_values("ts")
    x = x[x.ts >= "2019-12-25"]
    t = x.ts.values.astype("datetime64[s]").astype(np.int64)
    np.savez(f, t=t, o=x.open.values.astype(float), h=x.high.values.astype(float), l=x.low.values.astype(float), c=x.close.values.astype(float))
    return load(name)
def ep(ts): return int(pd.Timestamp(ts).value // 10**9)
def px_at(t, c, T, stale=900):
    """last close at or before epoch T; nan if older than `stale` seconds"""
    j = np.searchsorted(t, T, side="right") - 1
    if j < 0 or T - t[j] > stale: return np.nan, -1
    return c[j], j
def tstat(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    return x.mean() / (x.std(ddof=1) / len(x) ** .5) if len(x) > 3 and x.std() > 0 else np.nan
