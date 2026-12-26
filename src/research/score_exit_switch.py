"""Doc 464 part 1 - WHICH MARKET SUITS WHICH SCORE EXIT? RULES FIXED BEFORE THE RUN.
Docs 461-463: the wide trail (breakeven +25, trail 3 ATR) beat the tight trail (1 ATR) in 2020-25 and lost to it in 2026, on IG's own bars too.
Hypothesis (one, fixed): a wide trail pays when days are large against the stop and a tight trail when days are small; so switch on recent daily range.
STATE, known before the session opens: R20 = average of the last 20 completed New York cash sessions' (high - low) / close, in %.
THRESHOLD: the MEDIAN of R20 over 2020-2022 only. Nothing else is fitted. Rule SW: on a day with R20 above the threshold use the wide trail, else the tight.
Both books take the same entries rule (live window, with the 10:00-10:29 block, as demo runs from 28 Dec); the day's trades are taken from the run of
whichever exit the state selects (a position is never carried overnight, so days are independent).
Reported for T0 tight, W0 wide, SW switch: points per trade and total for 2020-22 (where the threshold was fitted), 2023-25 (unseen), 2026 (unseen),
worst month; and the tight-v-wide difference per day inside each state, by period, with t. PASS for SW (to DEMO as a candidate only): beats BOTH T0 and W0
in total points on 2023-25 AND on 2026, with worst month 2020-25 no worse than T0's. Also printed: R20 by year, so it is visible where 2026 sits."""
import sys, numpy as np, pandas as pd
_src = open("/home/claude/qlab/runs/research/checker_1219/faithful.py").read(); _ns = {}; exec(_src[:_src.index("\nrows = []")], _ns)
simf, SIG_LIVE, V, m, IDX = (_ns[k] for k in ("simf", "SIG_LIVE", "V", "m", "IDX")); H, L, C = _ns["H"], _ns["L"], _ns["C"]
ny = IDX.tz_convert("America/New_York"); cash = (m >= 570) & (m < 960); day = pd.Series(ny.strftime("%Y-%m-%d"), index=IDX)
g = pd.DataFrame({"h": H, "l": L, "c": C, "d": day.values})[cash].groupby("d").agg(h=("h", "max"), l=("l", "min"), c=("c", "last")); rng = 100 * (g.h - g.l) / g.c
R20 = rng.rolling(20).mean().shift(1); thr = R20[(R20.index >= "2020") & (R20.index < "2023")].median()
fill = m + 5; sg = np.where((fill >= 600) & (fill < 630), 0, SIG_LIVE); T = {}
for k, v in (("T0", "V0"), ("W0", "V4")):
    t = simf(sg, *V[v]); t["t"] = pd.to_datetime(t.t, utc=True); t["d"] = t.t.dt.tz_convert("America/New_York").dt.strftime("%Y-%m-%d"); t["hi"] = (t.d.map(R20) > thr).values; T[k] = t
T["SW"] = pd.concat([T["T0"][~T["T0"].hi], T["W0"][T["W0"].hi]]).sort_values("t")
P = {"2020-22 (fitted)": ("2020", "2023"), "2023-25 unseen": ("2023", "2026"), "2026 unseen": ("2026", "2027")}; out = [f"threshold: R20 median 2020-22 = {thr:.3f}%", "R20 mean by year: " + str(R20.groupby(R20.index.str[:4]).mean().round(2).to_dict()), "share of days above threshold by year: " + str(((R20 > thr).groupby(R20.index.str[:4]).mean() * 100).round(0).to_dict()), ""]
res = {}
for k, t in T.items():
    row = [f"{k}:"]
    for nm, (a, b) in P.items():
        x = t[(t.t >= a) & (t.t < b)]; res[(k, nm)] = x.pts.sum(); row.append(f"{nm} n {len(x)} {x.pts.mean():+.2f}/trade total {x.pts.sum():+.0f}")
    I = t[t.t < "2026"]; mon = I.groupby(I.t.dt.strftime("%Y-%m")).pts.sum(); res[(k, "wm")] = mon.min(); row.append(f"worst month 2020-25 {mon.min():+.0f}, months up {100*(mon>0).mean():.0f}%, 2020-25 t {I.pts.mean()/I.pts.std()*len(I)**.5:+.2f}"); out.append(" | ".join(row))
out.append("")
dT = T["T0"].groupby("d").pts.sum(); dW = T["W0"].groupby("d").pts.sum(); days = sorted(set(dT.index) | set(dW.index)); diff = (dW.reindex(days).fillna(0) - dT.reindex(days).fillna(0)); st = pd.Series(days, index=days).map(R20) > thr
for nm, (a, b) in P.items():
    for lab, mask in (("big-range days", st), ("small-range days", ~st)):
        x = diff[(diff.index >= a) & (diff.index < b) & mask.values]
        if len(x) > 5: out.append(f"wide minus tight, {nm}, {lab}: {len(x)} days, {x.mean():+.1f} pts/day, total {x.sum():+.0f}, t {x.mean()/x.std()*len(x)**.5:+.2f}")
ok = all(res[("SW", p)] > res[("T0", p)] and res[("SW", p)] > res[("W0", p)] for p in ("2023-25 unseen", "2026 unseen")) and res[("SW", "wm")] >= res[("T0", "wm")]
out.append(f"\nPASS (switch beats both on 2023-25 and 2026, worst month no worse than tight): {ok}")
open("/home/claude/qlab/runs/research/score_exit_switch.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n"); print("\n".join(out))
