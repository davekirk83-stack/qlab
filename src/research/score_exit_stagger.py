"""Doc 464 part 3 - DK 26 Dec 07:56: "How is the exit structured? Staggered? A fixed percentage gain? Trailing stop?"  RULES FIXED BEFORE THE RUN.
LIVE Score exit today: ONE position, all out together. Initial stop max(45 points, 1.5 ATR). Target 9 ATR (rarely reached). Once the trade has been
+25 points in profit the stop moves to breakeven (entry plus cost), and from then it trails 1 ATR behind the best price. Closed after 3 hours if still
open. No staggering, no fixed-gain exit.
TEST, same entries (live rule with the 10:00-10:29 NY block), same live-faithful mechanics, 2020-22 / 2023-25 / 2026 reported separately:
 L0  live exit (reference)
 F1  fixed gain: all out at +1 ATR, initial stop only           F2  all out at +2 ATR           F3  all out at +3 ATR
 S1  staggered: half out at +1 ATR; rest: stop to breakeven once the first half is banked, then held to the 3-hour cap (no trail)
 S2  staggered: half out at +1 ATR; rest: breakeven, then trail 3 ATR
 S3  staggered: half out at +2 ATR; rest: breakeven, then held to the cap
 S4  staggered: half out at +25 points; rest: live exit (breakeven +25, trail 1 ATR)
Result per trade = the average of the two halves (same total stake as live). PASS (to DEMO as a candidate): better than L0 per trade AND in total in all
three periods with the 2020-25 worst month no worse. Note for use: IG's minimum is 1p a point, so a staggered exit needs at least 2p a point."""
import sys, numpy as np, pandas as pd
_src = open("/home/claude/qlab/runs/research/checker_1219/faithful.py").read(); _ns = {}; exec(_src[:_src.index("\nrows = []")], _ns)
SIG_LIVE, m, IDX, O, H, L, C, A, cost, T, N = (_ns[k] for k in ("SIG_LIVE", "m", "IDX", "O", "H", "L", "C", "A", "cost", "T", "N"))
fill = m + 5; sig = np.where((fill >= 600) & (fill < 630), 0, SIG_LIVE)
def run(t1=None, t1pts=None, frac=0.5, be=25.0, trail=1.0, be_on_t1=False, final_tgt=9.0):
    """t1 (ATR) or t1pts (points): first-part target taking `frac` of the position (frac=1: fixed-gain exit of everything).
    Rest: be = points of open profit that move the stop to breakeven (None = never), or be_on_t1 = breakeven when the first part fills; trail in ATR or None."""
    out = []; busy = -1
    for i in np.flatnonzero(sig):
        if i <= busy or i + 1 >= N or not np.isfinite(A[i]): continue
        s = sig[i]; e = O[i + 1]; cst = cost[i + 1]; a = A[i]; sd = max(45.0, 1.5 * a); stop = e - s * sd; want = stop; tgt = e + s * final_tgt * a; best = e; beon = False; r = None
        x1 = None if (t1 is None and t1pts is None) else e + s * (t1 * a if t1 is not None else t1pts); got1 = None
        for j in range(i + 1, N):
            k = (T[j] - T[i]) // 300
            if k > 36: r = (O[j], j); break
            if (s == 1 and L[j] <= stop) or (s == -1 and H[j] >= stop):
                px = stop
                if (s == 1 and O[j] < stop) or (s == -1 and O[j] > stop): px = O[j]
                r = (px, j); break
            if x1 is not None and got1 is None and ((s == 1 and H[j] >= x1) or (s == -1 and L[j] <= x1)):
                got1 = x1 if not ((s == 1 and O[j] > x1) or (s == -1 and O[j] < x1)) else O[j]
                if frac >= 1: r = (got1, j); break
                if be_on_t1: beon = True; want = max(want, e + cst) if s == 1 else min(want, e - cst)
            if (s == 1 and H[j] >= tgt) or (s == -1 and L[j] <= tgt): r = (tgt, j); break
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
        busy = r[1]; rest = s * (r[0] - e) - cst; first = (s * (got1 - e) - cst) if got1 is not None else rest
        out.append({"t": IDX[i], "pts": rest if x1 is None else (frac * first + (1 - frac) * rest), "won": (rest if x1 is None else frac * first + (1 - frac) * rest) > 0})
    return pd.DataFrame(out)
PER = {"2020-22": ("2020", "2023"), "2023-25": ("2023", "2026"), "2026": ("2026", "2027")}
X = {"L0 live": {}, "F1 all out +1 ATR": dict(t1=1, frac=1, be=None, trail=None), "F2 all out +2 ATR": dict(t1=2, frac=1, be=None, trail=None), "F3 all out +3 ATR": dict(t1=3, frac=1, be=None, trail=None),
     "S1 half +1 ATR, rest BE then hold": dict(t1=1, be=None, trail=None, be_on_t1=True), "S2 half +1 ATR, rest BE + trail 3": dict(t1=1, be=None, trail=3.0, be_on_t1=True),
     "S3 half +2 ATR, rest BE then hold": dict(t1=2, be=None, trail=None, be_on_t1=True), "S4 half +25 pts, rest live": dict(t1pts=25.0)}
out = []; base = None
for lab, kw in X.items():
    t = run(**kw); s = [f"{lab:36s}"]; v = []
    for nm, (a, b) in PER.items():
        x = t[(t.t >= a) & (t.t < b)]; v += [x.pts.mean(), x.pts.sum()]; s.append(f"{nm}: n {len(x):4d} {x.pts.mean():+5.2f}/trade total {x.pts.sum():+6.0f} won {100*x.won.mean():.0f}%")
    I = t[t.t < "2026"]; mon = I.groupby(I.t.dt.strftime("%Y-%m")).pts.sum(); v.append(mon.min()); s.append(f"worst month {mon.min():+5.0f} months up {100*(mon>0).mean():.0f}% t(20-25) {I.pts.mean()/I.pts.std()*len(I)**.5:+.2f}")
    if base is None: base = v
    else: s.append("PASS" if all(v[i] > base[i] for i in range(6)) and v[6] >= base[6] else "no")
    out.append(" | ".join(s)); print(out[-1], flush=True)
open("/home/claude/qlab/runs/research/score_exit_stagger.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n")
