"""Doc 464 part 2 - DK 26 Dec 07:56: "Is there a best time to exit?"  SCORE on the US Tech 100. RULES FIXED BEFORE THE RUN.
Entries: live rule with the 10:00-10:29 New York block (as demo runs). Entry at the next bar's open, initial stop max(45, 1.5 ATR) as live, IG cost as
the checker's simulator. Three questions, each answered on 2020-22, 2023-25 and 2026 separately:
 Q1 THE PATH: with ONLY the initial stop (no breakeven, no trail, no target), what is the average result if the trade is closed N minutes after entry,
    N = 5, 10, 15, 20, 30, 45, 60, 90, 120, 180? (A trade stopped earlier keeps its stop loss.) Where the average peaks is the 'best time'.
 Q2 TIME STOP ON THE LIVE EXIT: live exit (breakeven +25, trail 1 ATR, target 9 ATR) but closed at the bar close N minutes after entry if still open,
    N = 15, 30, 60, 90, 120 against 180 (live).
 Q3 CLOCK: live exit, but everything still open is closed at a fixed New York time: 11:30, 13:00, 15:00, 15:55 (and no entries after it).
Q4 (added 26 Dec after Q1-Q3 were read, so it is a follow-up, not part of the first registration): Q1 showed the average still rising at 180 minutes
    in 2020-25. Is the 3-hour cap too SHORT? Live exit and stop-only, capped at 240, 300 and 390 minutes, against 180.
PASS for any variant (to DEMO as a candidate): better than the live exit in points per trade AND in total on 2020-22, 2023-25 AND 2026, with the worst
month of 2020-25 no worse. A variant chosen by looking at Q1 is not thereby proven; Q1 is description."""
import sys, numpy as np, pandas as pd
_src = open("/home/claude/qlab/runs/research/checker_1219/faithful.py").read(); _ns = {}; exec(_src[:_src.index("\nrows = []")], _ns)
SIG_LIVE, m, IDX, O, H, L, C, A, cost, T, N = (_ns[k] for k in ("SIG_LIVE", "m", "IDX", "O", "H", "L", "C", "A", "cost", "T", "N"))
fill = m + 5; sig = np.where((fill >= 600) & (fill < 630), 0, SIG_LIVE)
def run(maxbars=36, be=25.0, trail=1.0, clock=None, path=None):
    """Live-faithful loop (wall-clock cap, rejected stop moves, gap fills). maxbars = time stop in 5-min bars. be/trail None = initial stop only.
    clock = NY minute at which any open trade is closed (bar close) and after which no entries. path = list of bar counts to sample (Q1)."""
    out = []; busy = -1
    for i in np.flatnonzero(sig):
        if i <= busy or i + 1 >= N or not np.isfinite(A[i]): continue
        if clock is not None and m[i] + 5 >= clock: continue
        s = sig[i]; e = O[i + 1]; cst = cost[i + 1]; sd = max(45.0, 1.5 * A[i]); a = A[i]; stop = e - s * sd; want = stop; tgt = e + s * 9 * a; best = e; beon = False; r = None; snap = {}
        for j in range(i + 1, N):
            k = (T[j] - T[i]) // 300
            if k > maxbars: r = (O[j], j); break
            if (s == 1 and L[j] <= stop) or (s == -1 and H[j] >= stop):
                px = stop
                if (s == 1 and O[j] < stop) or (s == -1 and O[j] > stop): px = O[j]
                r = (px, j); break
            if be is not None and ((s == 1 and H[j] >= tgt) or (s == -1 and L[j] <= tgt)):
                px = tgt
                if (s == 1 and O[j] > tgt) or (s == -1 and O[j] < tgt): px = O[j]
                r = (px, j); break
            if path is not None and k in path and k not in snap: snap[k] = s * (C[j] - e) - cst
            if k >= maxbars or (clock is not None and m[j] + 5 >= clock): r = (C[j], j); break
            best = max(best, H[j]) if s == 1 else min(best, L[j])
            if be is not None and not beon and s * (best - e) >= be:
                beon = True
                if s * (e + s * cst - want) > 0: want = e + s * cst
            if trail is not None and beon:
                t_ = best - s * trail * a
                if s * (t_ - want) > 0: want = t_
            if s * (C[j] - want) > 0 and s * (want - stop) > 0: stop = want
        if r is None: continue
        busy = r[1]; fin = s * (r[0] - e) - cst; row = {"t": IDX[i], "pts": fin}
        if path is not None:
            for k in path: row[f"p{k}"] = snap.get(k, fin)     # stopped (or ended) before k: keeps its final result
        out.append(row)
    return pd.DataFrame(out)
PER = {"2020-22": ("2020", "2023"), "2023-25": ("2023", "2026"), "2026": ("2026", "2027")}; out = []
def line(lab, t, col="pts"):
    s = [f"{lab:34s}"]
    for nm, (a, b) in PER.items():
        x = t[(t.t >= a) & (t.t < b)]; s.append(f"{nm}: n {len(x):4d} {x[col].mean():+5.2f}/trade total {x[col].sum():+6.0f}")
    I = t[t.t < "2026"]; mon = I.groupby(I.t.dt.strftime("%Y-%m"))[col].sum(); s.append(f"worst month {mon.min():+5.0f} t(20-25) {I[col].mean()/I[col].std()*len(I)**.5:+.2f}"); return " | ".join(s)
pb = [1, 2, 3, 4, 6, 9, 12, 18, 24, 36]; q1 = run(be=None, trail=None, path=pb); out.append("Q1 THE PATH (initial stop only; result if closed N minutes after entry; same trades throughout)")
for k in pb: out.append(line(f"  closed after {5*k:3d} min", q1, f"p{k}"))
out.append("\nQ2 TIME STOP ON THE LIVE EXIT"); live = run(); out.append(line("  live (180 min cap)", live))
for k in (3, 6, 12, 18, 24): out.append(line(f"  live exit, closed at {5*k:3d} min", run(maxbars=k)))
out.append("\nQ3 CLOCK (live exit; all out and no entries after)")
for c, nm in ((690, "11:30"), (780, "13:00"), (900, "15:00"), (955, "15:55")): out.append(line(f"  all out by {nm} New York", run(clock=c)))
out.append("\nQ4 LONGER CAP")
for k in (36, 48, 60, 78): out.append(line(f"  live exit, cap {5*k:3d} min", run(maxbars=k)))
for k in (36, 48, 60, 78): out.append(line(f"  stop only, cap {5*k:3d} min", run(maxbars=k, be=None, trail=None)))
open("/home/claude/qlab/runs/research/score_exit_time.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n"); print("\n".join(out))
