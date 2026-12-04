"""Doc 331 part 2 - does the payrolls effect found on the flush-bid book (doc 331: dip entries on a payrolls day or the two trading days before it are much worse,
confirmed on two unseen indices) also hold for the DAILY dip strategies we trade or hold on demo? Daily data 2000-Nov 2026, the six published strategies of doc 306
(src/research/published_daily_index.py, rules unchanged) on US Tech 100 and S&P 500. Entry = signal day's close. 'Near payrolls' = the entry day is a payrolls day
(first Friday of the month) or one of the two trading days before it. Halves split at 2013. Descriptive; a sit-out is proposed only where near-payrolls entries are
worse in both halves on both indices."""
import sys, numpy as np, pandas as pd
sys.argv = ["x"]; src = open("src/research/published_daily_index.py").read(); exec(src[:src.index("mk = {")])
bd = pd.bdate_range("1999-12-01", "2027-01-31"); pos = {x.date(): i for i, x in enumerate(bd)}; NFP = set(x.date() for x in bd if x.dayofweek == 4 and x.day <= 7)
near = lambda dd: (pos.get(dd) is not None) and any(bd[j].date() in NFP for j in range(pos[dd], min(pos[dd] + 3, len(bd))))
def load(f):
    d = pd.read_csv(f"data_daily/{f}.csv", index_col=0); d.index = pd.to_datetime(d.index, utc=True); d = d.astype(float).dropna(); return d[d.high > d.low]
tt = lambda x: x.mean() / x.std() * np.sqrt(len(x)) if len(x) > 3 else np.nan
for nm in ("NDX", "SPX"):
    d = load(nm); print(f"\n== {nm}")
    for s, (e, x) in strategies(d).items():
        t = trades(d.close, e.fillna(False), x); col = [c for c in t.columns if c not in ("t0", "t1")][0]; r = t[col] * (1e4 if t[col].abs().max() < 1 else 100)
        nr = np.array([near(pd.Timestamp(a).date()) for a in t.t0]); h1 = (pd.to_datetime(t.t0).dt.year < 2013).values
        a, b = r[nr], r[~nr]
        if len(a) < 5: print(f'  {s:22s} never enters near payrolls'); continue
        print(f"  {s:22s} near payrolls n {len(a):4d} mean {a.mean():+7.1f}bp | others n {len(b):4d} mean {b.mean():+7.1f}bp | diff t {(a.mean() - b.mean()) / np.sqrt(a.var() / len(a) + b.var() / len(b)):+.2f}"
              f" | 2000-12: {r[nr & h1].mean():+.0f} vs {r[~nr & h1].mean():+.0f} | 2013-26: {r[nr & ~h1].mean():+.0f} vs {r[~nr & ~h1].mean():+.0f} | others-only t {tt(b):.2f} (all {tt(r):.2f})")
