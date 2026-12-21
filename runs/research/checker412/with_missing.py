"""Checker 412: Asia session recomputed with the refetched missing days added (scratchpad copy only; repo data untouched)."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/qlab/runs/research/checker412")
from load import load
d = load(); m = pd.read_pickle("/tmp/claude-0/-home-claude/6103913e-5d93-5930-ba67-b97312457994/scratchpad/duka/missing_bid.pkl"); m.index = m.index.tz_localize("UTC")
got = sorted(set(m.index.normalize().strftime("%Y-%m-%d"))); print("refetched days:", len(got), " ".join(got))
def asia(df):
    idx = df.index.values.astype("datetime64[ns]"); op = df.open.values; cl = df.close.values; tol = np.timedelta64(10, "m")
    days = pd.date_range("2020-01-01", "2026-11-27", freq="D")
    e = ((days - pd.Timedelta(days=1)).tz_localize("America/New_York") + pd.Timedelta(hours=19)).tz_convert("UTC").tz_localize(None).values.astype("datetime64[ns]")
    x = (days.tz_localize("Europe/London") + pd.Timedelta(hours=8)).tz_convert("UTC").tz_localize(None).values.astype("datetime64[ns]")
    p = np.clip(np.searchsorted(idx, e, "left"), 0, len(idx) - 1); pe = np.where(idx[p] - e <= tol, op[p], np.nan)
    q = np.clip(np.searchsorted(idx, x, "left") - 1, 0, len(idx) - 1); px = np.where(x - idx[q] <= tol, cl[q], np.nan)
    s = pd.Series(1e4 * (px / pe - 1), index=days); return s[(days.dayofweek >= 1) & (days.dayofweek <= 4)].dropna()
a0 = asia(d); full = pd.concat([d[["open", "high", "low", "close", "vol"]], m]); full = full[~full.index.duplicated()].sort_index(); a1 = asia(full)
new = a1[~a1.index.isin(a0.index)]
f = lambda s: f"n {len(s)} gross {s.mean():+.2f}bp t {s.mean()/(s.std()/len(s)**.5):+.2f} net(1.37) {s.mean()-1.37:+.2f} t {(s.mean()-1.37)/(s.std()/len(s)**.5):+.2f}"
print("repo data      :", f(a0)); print("with refetched :", f(a1))
print(f"the {len(new)} recovered nights: mean {new.mean():+.1f}bp sum {new.sum():+.0f}bp, positive {100*(new>0).mean():.0f}%"); print(new.round(0).to_string())
y = a1.groupby(a1.index.year).mean(); print("by year net with refetched:", " ".join(f"{v-1.37:+.2f}" for v in y))
