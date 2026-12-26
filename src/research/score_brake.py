"""Doc 462 part 2 - SCORE with a monthly loss brake. RULES FIXED BEFORE THE RUN. Live-faithful simulator (as docs 460-461); price file rebuilt the way
the 19 Dec check built it (calibration: live 2020-25 must be +0.30 +/- 0.02, else STOP and report only that).
Doc 461: blocking 10:00-10:59 NY and widening the trail to 3 ATR gave +1.95 a trade (t 2.2) with every year 2020-25 positive, but a deeper worst
month (-867 v -759) and a poor 2026. A brake is the standard answer to a deep month: once the month-to-date result reaches -X points, no new trades
until the next calendar month (decided from trades already closed at the time of entry; no look-ahead).
Variants: S0 live | S0+brake400 | A2 block 10:00-10:59 | A2+brake400 | B2 block 10:00-10:59 + BE25/trail 3 ATR | B2+brake400 | B2+brake600 | B2+brake250.
In-sample 2020-25 (halves 2020-22 / 2023-25). UNSEEN = the whole of 2026, ALL days and ALL trades (checker 460: the complete-days filter flattered).
ADOPT to DEMO if against S0: higher mean per trade AND higher total on 2020-25, higher mean in both halves, worst month no worse, AND 2026 total points
not lower than live's. Reported: per year, months up, worst month, longest losing run of months."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/qlab/runs/research/checker_1219")
from faithful import simf, SIG_LIVE, V, m
fill = m + 5; blk = np.where((fill >= 600) & (fill < 660), 0, SIG_LIVE)
def brake(t, X):
    if X is None: return t
    keep = []; cur = None; s = 0.0
    for r in t.itertuples():
        mo = r.t.strftime("%Y-%m")
        if mo != cur: cur = mo; s = 0.0
        if s <= -X: keep.append(False); continue
        keep.append(True); s += r.pts
    return t[np.array(keep)]
T = {}
for k, (sg, v) in {"S0": (SIG_LIVE, "V0"), "A2": (blk, "V0"), "B2": (blk, "V4")}.items():
    t = simf(sg, *V[v]); t["t"] = pd.to_datetime(t.t, utc=True); T[k] = t
X = [("S0 live", "S0", None), ("S0 + brake 400", "S0", 400), ("A2 block 10:00-10:59", "A2", None), ("A2 + brake 400", "A2", 400), ("B2 block + wide trail", "B2", None),
     ("B2 + brake 250", "B2", 250), ("B2 + brake 400", "B2", 400), ("B2 + brake 600", "B2", 600)]
rows = []; yrs = {}
for lab, k, x in X:
    t = brake(T[k], x); I = t[t.t < "2026"]; U = t[t.t >= "2026"]; mon = I.groupby(I.t.dt.strftime("%Y-%m")).pts.sum(); neg = (mon < 0).astype(int); run = int((neg.groupby((neg != neg.shift()).cumsum()).cumsum()).max())
    rows.append(dict(variant=lab, n=len(I), mean=round(I.pts.mean(), 2), t=round(I.pts.mean() / I.pts.std() * len(I) ** .5, 2), total=round(I.pts.sum()), h1=round(I[I.t < "2023"].pts.mean(), 2), h2=round(I[I.t >= "2023"].pts.mean(), 2),
        worst_month=round(mon.min()), months_up=round(100 * (mon > 0).mean()), losing_run=run, u_n=len(U), u_mean=round(U.pts.mean(), 2), u_total=round(U.pts.sum()), u_worst_month=round(U.groupby(U.t.dt.strftime("%Y-%m")).pts.sum().min())))
    yrs[lab] = t.groupby(t.t.dt.year).pts.sum().round()
R = pd.DataFrame(rows); b = R.iloc[0]; out = []
if abs(b["mean"] - 0.30) > 0.02: out = [f"CALIBRATION FAILED: live {b['mean']} v 0.30. No verdicts."]
else:
    out = ["CALIBRATION OK", R.to_string(index=False), ""]
    for _, r in R.iloc[1:].iterrows():
        ok = [r["mean"] > b["mean"], r.total > b.total, r.h1 > b.h1, r.h2 > b.h2, r.worst_month >= b.worst_month, r.u_total >= b.u_total]
        out.append(f"{r.variant:24s} {'ADOPT (demo)' if all(ok) else 'not adopted'}  [mean, total, h1, h2, worst month, 2026 total] {ok}")
    out += ["", "total points by year", pd.DataFrame(yrs).T.to_string()]
open("/home/claude/qlab/runs/research/score_brake.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n"); print("\n".join(out))
