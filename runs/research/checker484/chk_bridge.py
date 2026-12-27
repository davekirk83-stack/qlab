"""Checker 484 - why does the as-dealt 15:40 split differ from the daily-close split? Bridge variants, 2020-2026, Wilder ATR."""
import numpy as np, pandas as pd, sys
sys.path.insert(0, "/home/claude/qlab/runs/research/checker484")
from chk_daily import load, prep, tstat, cluster_diff
from chk_minute import build, trades
R = "/home/claude/qlab/"; OUT = []
def P(*a):
    s = " ".join(str(x) for x in a); print(s); OUT.append(s)
SY = {"NDX": "USATECHIDXUSD", "SPX": "USA500IDXUSD", "RUT": "USSC2000IDXUSD"}
B = {dk: build(sym, dk, True) for dk, sym in SY.items()}
def show(lab, X, hc="hi"):
    X = X.dropna(subset=[hc]); H, L = X[X[hc] == 1], X[X[hc] == 0]; b, t, _ = cluster_diff(X, hicol=hc)
    per = " ".join(f"{m} {X[(X.m == m) & (X[hc] == 1)].net.mean():+.2f}/{X[(X.m == m) & (X[hc] == 0)].net.mean():+.2f}" for m in SY)
    P(f"{lab:78s} HIGH n {len(H):3d} {H.net.mean():+.3f}  LOW n {len(L):3d} {L.net.mean():+.3f}  diff {b:+.3f} (t {t:+.2f}) | {per}")
def run(**kw):
    return pd.concat([trades(B[m][0], B[m][1], m, "fullhi", **kw) for m in SY]).reset_index(drop=True)
X = run(); show("A. as dealt (15:40 signal, 15:40 entry/exit, round-the-clock stop), state prev close", X)
show("A2. same trades, state at the same day's close (not knowable at 15:40)", X, "hi_same")
show("B. as A but no stop at all", run(k=99.0))
show("C. as A with costs removed (gross)", run(cost=0.0, night=0.0))
# D. signal taken from the DAILY bar (needs the close: look-ahead), entry still at the 15:40 price, as-dealt exits
Ts = []
for m in SY:
    S, bars = B[m][0].copy(), B[m][1]; D = prep(load(m), True); S["ibs"] = D.ibs.reindex(S.index).values; Ts.append(trades(S, bars, m, "fullhi"))
show("D. signal from the final daily bar (look-ahead), 15:40 entry/exit", pd.concat(Ts))
# E. 15:40 signal, but entry and exit at the DAILY close and daily-bar exit test (close > previous daily high), daily stop
Ts = []
for m in SY:
    S = B[m][0]; D = prep(load(m), True); D = D[D.index >= "2019-12-01"]; sig = pd.Series(False, index=D.index); sig[S.index[S.ibs < 0.2]] = True
    o, h, l, c, a = (D[x].values for x in ("open", "high", "low", "close", "atr")); idx = D.index; n = len(D); i = 21; rows = []; sg = sig.values
    while i < n - 1:
        if sg[i]:
            e = c[i]; stop = e - 5 * a[i - 1]; x = None
            for j in range(i + 1, min(i + 5, n - 1) + 1):
                if o[j] <= stop: x = o[j]; break
                if l[j] <= stop: x = stop; break
                if c[j] > h[j - 1] or j == i + 5: x = c[j]; break
            if x is None: break
            rows.append(dict(m=m, t=idx[i], net=(x / e - 1) * 100 - 0.04 - 0.025 * (idx[j] - idx[i]).days, hi=D.hi.values[i - 1])); i = j
        else: i += 1
    Ts.append(pd.DataFrame(rows))
show("E. 15:40 signal, but dealt at the official close with daily-bar exits", pd.concat(Ts))
T = pd.read_csv(R + "runs/research/checker484/trades_daily.csv", parse_dates=["t", "tx"]); T = T[(T.t >= "2020-01-02") & (T.t <= "2026-11-25")]
show("F. pure daily-close rule (the finding's form), state at signal close", T)
show("F2. pure daily-close rule, state at previous close", T, "hi_prev")
# where does the HIGH-state daily profit come from: the last 20 minutes of the signal day?
for m in SY:
    S = B[m][0]; D = prep(load(m), True); d = T[T.m == m].set_index("t"); j = d.index.intersection(S.index)
    last20 = (S.dclose[j] / S.p[j] - 1) * 100 * (S.dclose[j] / D.close[j]).pipe(lambda q: 1)  # CFD 15:40 price to official close, % (cash/CFD basis ignored)
    P(f"   {m}: on daily-rule signal days, move from the 15:40 CFD price to the official close: HIGH {last20[d.hi[j] == 1].mean():+.3f}%  LOW {last20[d.hi[j] == 0].mean():+.3f}%  (negative = buying at 15:40 is dearer than buying the close)")
open(R + "runs/research/checker484/out_bridge.txt", "w").write("\n".join(OUT) + "\n")
