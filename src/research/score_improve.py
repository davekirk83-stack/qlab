"""Doc 461 (DK 26 Dec 07:11: "Find ways to improve these, and all our books"). SCORE: build the better version from what doc 460 found.
RULES FIXED BEFORE THE RUN. Simulator = checker's live-faithful one (as doc 460). Control S0 = live (all cash-session fills, breakeven +25, trail 1 ATR).
Found in doc 460: fills 10:00-10:29 NY lose (-3.87, n 861) and so do 10:30-10:59 (-2.70, n 569); looser exits earn more per trade in both halves but
deepen the worst month. Hypothesis: with the losing hour removed, the looser exit no longer costs a deeper worst month.
Variants (block = no fills in the window, by fill time = signal bar start + 5 min, New York):
  A1 block 10:00-10:29, live exit            (doc 460's S3, repeated as the reference)
  A2 block 10:00-10:59, live exit
  B1 block 10:00-10:29, breakeven +25 / trail 3 ATR (V4)
  B2 block 10:00-10:59, V4
  B3 block 10:00-10:59, breakeven +50 / trail 1 ATR (V5)
  B4 block 10:00-10:59, no breakeven or trail (V1)
ADOPT to DEMO if against S0: higher mean points per trade 2020-25 AND in both halves AND on the hold-out (Aug-Dec 2026, complete days, with the all-days
figure shown beside it) AND worst calendar month no worse AND total points higher. Reported too: t-stat, share of months positive, worst month,
points per trading day (what a 'daily profit' would look like), and the same by year 2020..2026."""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "/home/claude/qlab/runs/research/checker_1219")
from faithful import simf, SIG_LIVE, V, m, IDX
ny = IDX.tz_convert("America/New_York"); mm = ny.hour * 60 + ny.minute; cnt = pd.Series(((mm >= 570) & (mm < 960)).astype(int), index=ny.strftime("%Y-%m-%d")).groupby(level=0).sum(); clean = set(cnt[cnt >= 78].index)
fill = m + 5; blk = lambda lo, hi: np.where((fill >= lo) & (fill < hi), 0, SIG_LIVE)
X = {"S0 live": (SIG_LIVE, "V0"), "A1 block 10:00-10:29": (blk(600, 630), "V0"), "A2 block 10:00-10:59": (blk(600, 660), "V0"), "B1 block 10:00-10:29 + BE25/trail3": (blk(600, 630), "V4"),
     "B2 block 10:00-10:59 + BE25/trail3": (blk(600, 660), "V4"), "B3 block 10:00-10:59 + BE50/trail1": (blk(600, 660), "V5"), "B4 block 10:00-10:59 + no BE/trail": (blk(600, 660), "V1")}
rows = []; yrs = {}
for k, (sg, v) in X.items():
    t = simf(sg, *V[v]); t["t"] = pd.to_datetime(t.t, utc=True); d = t.t.dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d"); t["clean"] = d.isin(clean).values; t["day"] = d.values
    I = t[t.t < "2026"]; H = t[t.t >= "2026-08-01"]; mon = I.groupby(I.t.dt.strftime("%Y-%m")).pts.sum(); days = I.groupby("day").pts.sum(); ndays = cnt[(cnt.index < "2026")].shape[0]
    rows.append(dict(variant=k, n=len(I), mean=round(I.pts.mean(), 2), t=round(I.pts.mean() / I.pts.std() * len(I) ** .5, 2), total=round(I.pts.sum()), h1=round(I[I.t < "2023"].pts.mean(), 2), h2=round(I[I.t >= "2023"].pts.mean(), 2),
        hold_clean=round(H[H.clean].pts.mean(), 2), hold_all=round(H.pts.mean(), 2), hold_n=len(H), worst_month=round(mon.min()), months_up=round(100 * (mon > 0).mean()), pts_per_day=round(I.pts.sum() / ndays, 2), days_up=round(100 * (days > 0).mean()),
        win=round(100 * (I.pts > 0).mean())))
    yrs[k] = t.groupby(t.t.dt.year).pts.sum().round(); print(rows[-1], flush=True)
R = pd.DataFrame(rows); b = R.iloc[0]; out = [R.to_string(index=False), ""]
for _, r in R.iloc[1:].iterrows():
    ok = [r["mean"] > b["mean"], r.h1 > b.h1, r.h2 > b.h2, r.hold_clean > b.hold_clean, r.worst_month >= b.worst_month, r.total > b.total]
    out.append(f"{r.variant:38s} {'ADOPT (demo)' if all(ok) else 'not adopted'}  [mean, h1, h2, hold(clean), worst month, total] {ok}   hold all-days {r.hold_all:+.2f} v {b.hold_all:+.2f}")
out += ["", "total points by year", pd.DataFrame(yrs).T.to_string()]
open("/home/claude/qlab/runs/research/score_improve.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n"); print("\n".join(out))
