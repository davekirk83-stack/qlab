"""Doc 467 - SCORE: WHICH SIGNALS ARE WORTH TAKING? RULES FIXED BEFORE THE RUN.
Checker 465: 12% of live Score trades never dip 0.25 ATR in their first 30 minutes and make all the profit (+40 a trade, 94% won); the other 88% lose.
Question: does anything KNOWN WHEN THE SIGNAL FIRES separate good signals from bad?
Signals: live rule with the 10:00-10:29 NY block. Outcome of a signal = result of the live exit from a market entry (live-faithful mechanics).
FEATURES (all known at the signal bar's close; fixed list, no others will be added after seeing results):
  trig   trigger score            setup  setup score              atrp   ATR as % of price
  barsz  signal bar's range / ATR  ext    how far the close is beyond the session's prior high (longs) or low (shorts), in ATR (negative = inside)
  tod    New York minute of the fill   dayrun  move from the session open to the signal close, in the trade's direction, in ATR   side   long / short
PART A (description): every signal scored independently (as if no other trade were open), each feature cut into thirds at the 2020-22 cut points;
  mean result per third for 2020-22, 2023-25 and 2026.
PART B (test): for each feature, the proper one-position-at-a-time simulation with the WORST 2020-22 third removed (for side: the worse side removed).
  A filter is a CANDIDATE (to the independent checker, then demo) only if against the unfiltered book total points are higher in 2020-22, 2023-25 AND
  2026 and the 2020-25 worst month is no worse. 2023-25 and 2026 play no part in choosing which third to remove.
With eight features, one passing by luck is plausible (roughly a 1-in-8 chance each for a coin-flip feature to agree in two unseen periods, so about a
40% chance that at least one of eight does): a pass here is a lead for the checker, not a finding."""
import sys, numpy as np, pandas as pd
_src = open("/home/claude/qlab/runs/research/checker_1219/faithful.py").read(); _ns = {}; exec(_src[:_src.index("\nrows = []")], _ns)
simf, SIG_LIVE, V, m, IDX, O, H, L, C, A, T, N, S = (_ns[k] for k in ("simf", "SIG_LIVE", "V", "m", "IDX", "O", "H", "L", "C", "A", "T", "N", "S"))
fill = m + 5; sig = np.where((fill >= 600) & (fill < 630), 0, SIG_LIVE); ny = IDX.tz_convert("America/New_York"); day = ny.strftime("%Y-%m-%d").values; cash = (m >= 570) & (m < 960)
d = pd.DataFrame({"h": np.where(cash, H, np.nan), "l": np.where(cash, L, np.nan), "o": np.where(cash, O, np.nan), "day": day}); g = d.groupby("day")
ph = g.h.cummax().shift(1).where(d.day == d.day.shift(1)).values; pl = g.l.cummin().shift(1).where(d.day == d.day.shift(1)).values; so = g.o.transform("first").values
F = pd.DataFrame({"trig": S.trigger.values, "setup": S.setup.values, "atrp": 100 * A / C, "barsz": (H - L) / A, "ext": np.where(sig == 1, (C - ph) / A, (pl - C) / A), "tod": fill.astype(float), "dayrun": sig * (C - so) / A, "side": sig.astype(float)}, index=IDX)
ii = np.flatnonzero(sig); PER = {"2020-22": ("2020", "2023"), "2023-25": ("2023", "2026"), "2026": ("2026", "2027")}; out = []
# Part A: independent outcomes: simulate each signal alone
res = np.full(N, np.nan)
for i in ii:
    one = np.zeros(N, int); one[i] = sig[i]; t = simf(one, *V["V0"])
    if len(t): res[i] = t.pts.iloc[0]
X = F.iloc[ii].copy(); X["pts"] = res[ii]; X = X.dropna(subset=["pts"]); tr = X[X.index < "2023"]; cuts = {}
out.append(f"PART A: {len(X)} signals scored independently; mean result by third (cut at 2020-22 thirds)")
for f in ("trig", "setup", "atrp", "barsz", "ext", "tod", "dayrun"):
    q1, q2 = tr[f].quantile([1/3, 2/3]); cuts[f] = (q1, q2); row = [f"  {f:7s} cuts {q1:8.2f} {q2:8.2f}"]
    for nm, (a, b) in PER.items():
        x = X[(X.index >= a) & (X.index < b)]; lo, mid, hi = x[x[f] <= q1].pts, x[(x[f] > q1) & (x[f] <= q2)].pts, x[x[f] > q2].pts
        row.append(f"{nm}: low {lo.mean():+5.2f} (n {len(lo)}) mid {mid.mean():+5.2f} high {hi.mean():+5.2f} (n {len(hi)})")
    out.append(" | ".join(row))
row = ["  side              "]
for nm, (a, b) in PER.items():
    x = X[(X.index >= a) & (X.index < b)]; row.append(f"{nm}: long {x[x.side == 1].pts.mean():+5.2f} (n {(x.side == 1).sum()}) short {x[x.side == -1].pts.mean():+5.2f} (n {(x.side == -1).sum()})")
out.append(" | ".join(row)); print("\n".join(out), flush=True)
# Part B: proper simulation with the worst 2020-22 third removed
def tot(sg):
    t = simf(sg, *V["V0"]); t["t"] = pd.to_datetime(t.t, utc=True); I = t[t.t < "2026"]; mon = I.groupby(I.t.dt.strftime("%Y-%m")).pts.sum()
    return [t[(t.t >= a) & (t.t < b)].pts.sum() for a, b in PER.values()] + [mon.min(), len(t), I.pts.mean() / I.pts.std() * len(I) ** .5]
b = tot(sig); out.append(f"\nPART B: unfiltered  totals {b[0]:+.0f} / {b[1]:+.0f} / {b[2]:+.0f}  worst month {b[3]:+.0f}  trades {b[4]}  t(20-25) {b[5]:+.2f}")
fv = {f: F[f].values for f in F.columns}
for f in ("trig", "setup", "atrp", "barsz", "ext", "tod", "dayrun", "side"):
    if f == "side":
        w = 1 if tr[tr.side == 1].pts.mean() < tr[tr.side == -1].pts.mean() else -1; drop = fv["side"] == w; lab = f"drop {'longs' if w == 1 else 'shorts'}"
    else:
        q1, q2 = cuts[f]; means = [tr[tr[f] <= q1].pts.mean(), tr[(tr[f] > q1) & (tr[f] <= q2)].pts.mean(), tr[tr[f] > q2].pts.mean()]; w = int(np.argmin(means))
        drop = (fv[f] <= q1) if w == 0 else ((fv[f] > q1) & (fv[f] <= q2)) if w == 1 else (fv[f] > q2); lab = f"drop {['low', 'middle', 'high'][w]} third"
    v = tot(np.where(drop, 0, sig)); ok = v[0] > b[0] and v[1] > b[1] and v[2] > b[2] and v[3] >= b[3]
    out.append(f"  {f:7s} {lab:18s} totals {v[0]:+6.0f} / {v[1]:+6.0f} / {v[2]:+6.0f}  worst month {v[3]:+5.0f}  trades {v[4]}  t(20-25) {v[5]:+.2f}  {'CANDIDATE' if ok else 'no'}"); print(out[-1], flush=True)
open("/home/claude/qlab/runs/research/score_signal_quality.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n")
