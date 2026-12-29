"""Doc 509 - MAP (no rule): do the two crypto paper books lose most when their resting bids are hit FAST and AGAINST the daily trend?
The range map (docs 507, 508) rated a resting order at an edge reached on a spike the worst entry measured (36% on an even bet) and fading against the
daily trend a loser. Both paper books rest bids. Campaigns are the books' own backtests: liquidation ladder (liq_books_review.runA, weights 10/20/30/40,
BTC 15-minute 2020-26) and DK v2 longs (dk_v2_review.run, weights 20/30/30/20 as the paper book now runs, 2021-26).
For each campaign, at its FIRST FILL, using only bars before it:  SPEED = how far price fell to the fill over the previous 4 hours, as a share of the
14-day average daily range (slow under 0.25, medium 0.25-0.5, fast over 0.5);  TREND = daily EMA 50 above / below EMA 200 (yesterday's values).
Shown: campaigns, mean % of budget, total, share that became full ladders, and the two halves of the record. A filter is only worth testing as a book
change if a bucket is clearly negative in BOTH halves."""
import warnings; warnings.filterwarnings("ignore")
import sys, io, contextlib; sys.path.insert(0, "src")
import numpy as np, pandas as pd
def feats(U, H, L, C, kf, px):
    s = pd.Series(C, index=U); dl = pd.DataFrame({"h": pd.Series(H, index=U).resample("1D").max(), "l": pd.Series(L, index=U).resample("1D").min(), "c": s.resample("1D").last()}).dropna()
    adr = ((dl.h - dl.l) / dl.c).rolling(14).mean().shift(1); up = (dl.c.ewm(span=50, adjust=False).mean() > dl.c.ewm(span=200, adjust=False).mean()).shift(1); d = U[kf].floor("1D")
    return (H[max(kf - 16, 0):kf].max() - px) / px / adr.get(d, np.nan), bool(up.get(d, False))
def table(name, T):
    T = T.dropna(subset=["speed"]); T["sp"] = pd.cut(T.speed, [-9, 0.25, 0.5, 99], labels=["slow", "medium", "fast"]); h = T.index[len(T) // 2]
    def ln(g): return f"{len(g):4d} | mean {g.r.mean():+.3f} | total {g.r.sum():+6.1f} | full ladders {(g.n == 4).mean():.0%} | first half {g[g.index < h].r.mean():+.3f} ({(g.index < h).sum()}) second half {g[g.index >= h].r.mean():+.3f} ({(g.index >= h).sum()})"
    print(f"\n== {name}: {len(T)} campaigns, split at {h:%b %Y}\n  all                       {ln(T)}")
    for k, g in T.groupby("sp", observed=True): print(f"  hit {k:6s}                {ln(g)}")
    for k, g in T.groupby("up"): print(f"  daily trend {'up  ' if k else 'down'}          {ln(g)}")
    for (a, b), g in T.groupby(["up", "sp"], observed=True): print(f"  trend {'up  ' if a else 'down'}, hit {b:6s}    {ln(g)}")
    print("  by year, fast hits in a downtrend: " + ", ".join(f"{y} {g.r.sum():+.1f} ({len(g)})" for y, g in T[(~T.up) & (T.sp == 'fast')].groupby(T[(~T.up) & (T.sp == 'fast')].index.year)))
with contextlib.redirect_stdout(io.StringIO()):
    import liq_book as LB
    src = open("src/research/liq_books_review.py").read(); exec(src.split('print("A ladder book, weights")')[0].split("import numpy as np, pandas as pd")[1].replace("with contextlib.redirect_stdout(io.StringIO()): import liq_book as LB", ""))
rows = []; busy = -1
for j, lvl, tgt, near in E.values:
    j = int(j)
    if j <= busy: continue
    r = ladder(j, lvl, (.1, .2, .3, .4))
    if r is None: continue
    kf = next((k for k in range(j, min(N, j + 193)) if L[k] <= lvl), j); sp, up = feats(U, H, L, C, kf, lvl); rows.append((U[j], r[0], r[1], sp, up)); busy = j + 96
table("LIQUIDATION LADDER", pd.DataFrame(rows, columns=["t", "r", "n", "speed", "up"]).set_index("t"))
s2 = open("src/research/dk_v2_review.py").read().split('d = A.coin("BTCUSDT")')[0].split("import os, sys, re, numpy as np, pandas as pd")[1]
a = 'out.append((U[j], res / lvl * 100, sum(done), U[k1].hour if k1 is not None else -1))'; assert a in s2; s2 = s2.replace(a, 'out.append((U[j], res / lvl * 100, sum(done), k1 if k1 is not None else -1, rungs[0]))')
a = 'columns=["t", "r", "n", "fh"]'; assert a in s2; s2 = s2.replace(a, 'columns=["t", "r", "n", "k1", "px"]'); import os, re; exec(s2)
d = A.coin("BTCUSDT"); T = run(d, wts=(.2, .3, .3, .2)); U2, H2, L2, C2 = d.index, d.high.values, d.low.values, d.close.values
f = [feats(U2, H2, L2, C2, int(k), p) if k >= 0 else (np.nan, False) for k, p in zip(T.k1, T.px)]; T["speed"] = [x[0] for x in f]; T["up"] = [x[1] for x in f]; table("DK v2 LONGS", T)
