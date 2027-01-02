"""S10 (improvements register; weekly report 31 Dec; weekly review 2 Jan 2027): SCORE on the US Tech 100 - a LOOSER TRAIL for trades entered
from 10:00 New York (15:00 UTC in winter) onward. Evidence that raised it: on 31 Dec the NQ fall ran 220-254 points past both live Score exits
(15:05 and 15:35 UTC entries); the week's live trades entered in UTC hour 15 averaged +35 points. A handful of live trades = a hypothesis only.
RULES FIXED BEFORE THE RUN (committed before any output exists):
 Simulator: the checker's live-faithful Score loop (runs/research/checker_1219/faithful.py, as reused by score_exit_time.py): live entries
   (SIG_LIVE, no 10:00-10:29 block - that is demo only), entry at the next bar's open, initial stop max(45, 1.5 ATR), target 9 ATR, 3h wall-clock cap,
   stop moves beyond the completed bar's close rejected, gap fills at the open, IG cost per trade.
 Baseline: live exit on every trade (breakeven +25 pts, then trail 1 ATR).
 Variants change the exit ONLY for trades whose fill (NY minute of the entry bar) is in the window; every other trade keeps the live exit:
   windows  W1 = fill 10:00-15:59 NY (everything from 10:00 on)   W2 = fill 10:00-10:59 NY (UTC hour 15 in winter - the live evidence)
   exits    X1 = breakeven +25, trail 2 ATR   X2 = breakeven +25, trail 3 ATR   X3 = breakeven +50, trail 1 ATR   X4 = no breakeven, no trail
 Periods: 2020-22, 2023-25 (the two in-sample halves) and 2026 (hold-out). Worst month over 2020-25.
 PASS (to DEMO as a candidate): better than the live exit in points per trade AND in total points in 2020-22, 2023-25 AND 2026, with the
   2020-25 worst month no worse. Anything else: not adopted; a failure rejects that exit/window pair, not the idea of a looser trail."""
import numpy as np, pandas as pd
_src = open("/home/claude/qlab/runs/research/checker_1219/faithful.py").read(); _ns = {}; exec(_src[:_src.index("\nrows = []")], _ns)
SIG_LIVE, m, IDX, O, H, L, C, A, cost, T, N = (_ns[k] for k in ("SIG_LIVE", "m", "IDX", "O", "H", "L", "C", "A", "cost", "T", "N"))
LIVE = (25.0, 1.0)
EXITS = {"X1 BE+25 trail 2 ATR": (25.0, 2.0), "X2 BE+25 trail 3 ATR": (25.0, 3.0), "X3 BE+50 trail 1 ATR": (50.0, 1.0), "X4 no BE, no trail": (None, None)}
WINDOWS = {"W1 fill 10:00-15:59 NY": (600, 960), "W2 fill 10:00-10:59 NY": (600, 660)}
def run(win=None, alt=LIVE):
    out = []; busy = -1
    for i in np.flatnonzero(SIG_LIVE):
        if i <= busy or i + 1 >= N or not np.isfinite(A[i]): continue
        fill = m[i] + 5; inwin = win is not None and win[0] <= fill < win[1]
        be, trail = alt if inwin else LIVE
        s = SIG_LIVE[i]; e = O[i + 1]; cst = cost[i + 1]; sd = max(45.0, 1.5 * A[i]); a = A[i]; stop = e - s * sd; want = stop; tgt = e + s * 9 * a
        best = e; beon = False; r = None
        for j in range(i + 1, N):
            k = (T[j] - T[i]) // 300
            if k > 36: r = (O[j], j); break
            if (s == 1 and L[j] <= stop) or (s == -1 and H[j] >= stop):
                px = stop
                if (s == 1 and O[j] < stop) or (s == -1 and O[j] > stop): px = O[j]
                r = (px, j); break
            if (s == 1 and H[j] >= tgt) or (s == -1 and L[j] <= tgt):
                px = tgt
                if (s == 1 and O[j] > tgt) or (s == -1 and O[j] < tgt): px = O[j]
                r = (px, j); break
            if k >= 36: r = (C[j], j); break
            best = max(best, H[j]) if s == 1 else min(best, L[j])
            if be is not None and not beon and s * (best - e) >= be:
                beon = True
                if s * (e + s * cst - want) > 0: want = e + s * cst
            if trail is not None and beon:
                t_ = best - s * trail * a
                if s * (t_ - want) > 0: want = t_
            if s * (C[j] - want) > 0 and s * (want - stop) > 0: stop = want
        if r is None: continue
        busy = r[1]; out.append({"t": IDX[i], "pts": s * (r[0] - e) - cst, "inwin": inwin})
    return pd.DataFrame(out)
PER = {"2020-22": ("2020", "2023"), "2023-25": ("2023", "2026"), "2026": ("2026", "2027")}
def stats(t):
    d = {}
    for nm, (a, b) in PER.items():
        x = t[(t.t >= a) & (t.t < b)]; d[nm] = (len(x), x.pts.mean(), x.pts.sum())
    I = t[t.t < "2026"]; d["worst"] = I.groupby(I.t.dt.strftime("%Y-%m")).pts.sum().min(); d["t2025"] = I.pts.mean() / I.pts.std() * len(I) ** .5
    return d
def fmt(lab, d):
    return f"{lab:46s} " + " | ".join(f"{nm}: n {d[nm][0]:4d} {d[nm][1]:+5.2f}/tr tot {d[nm][2]:+6.0f}" for nm in PER) + f" | worst month {d['worst']:+5.0f} t(20-25) {d['t2025']:+.2f}"
out = []; base = stats(run()); out.append(fmt("LIVE exit (all trades)", base))
for wn, w in WINDOWS.items():
    nin = run(win=w)["inwin"].sum(); out.append(f"\n{wn}: {nin} of the trades fall in the window")
    for xn, x in EXITS.items():
        d = stats(run(win=w, alt=x)); ok = all(d[p][1] > base[p][1] and d[p][2] > base[p][2] for p in PER) and d["worst"] >= base["worst"]
        fails = [p for p in PER if not (d[p][1] > base[p][1] and d[p][2] > base[p][2])] + ([] if d["worst"] >= base["worst"] else ["worst month"])
        out.append(fmt("  " + xn, d) + ("  -> PASS" if ok else f"  -> no (fails: {', '.join(fails)})"))
open("/home/claude/qlab/runs/research/score_s10_trail.txt", "w").write(__doc__ + "\n\n" + "\n".join(out) + "\n"); print("\n".join(out))
