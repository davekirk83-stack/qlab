"""Doc 465a part 2 - SCORE: ADD TO THE TRADES THAT DO NOT COME BACK. RULES FIXED BEFORE THE RUN.
Checker 465 voided the pullback-order result (my simulator let an unfilled order be replaced, with hindsight, by later signals; tradeable versions show
no edge). Its one solid finding: the 12% of live trades that never trade 0.25 ATR back against the entry in their first 30 minutes made +40 points a
trade and won 94% of the time. So the dip is not the opportunity; the absence of a dip is the information.
Everything here is ONE position managed from a market entry exactly as live (no resting entry orders, so no order-handling question):
 E0  live (market entry, live exit; signals = live rule with the 10:00-10:29 NY block)
 N1  if, 30 minutes after entry, the trade is still open and has never traded 0.25 ATR against the entry price, ADD the same size again at the next
     bar's open. The whole position keeps the live stop logic (breakeven and trail as live, measured from the ORIGINAL entry; the add pays its own cost).
 N2  same test at 15 minutes        N3  same at 30 minutes but the bar must also be in profit by at least 0.5 ATR at that time
 N4  as N1 but add HALF size
Result in points per unit of live stake (so an added trade counts its extra size). PASS (to DEMO as a candidate): more total points than E0 in 2020-22,
2023-25 AND 2026; points per unit of size actually used no lower than E0's in each period (so it is not just more size); worst month 2020-25 no more
than 1.25x E0's. Reported: how many trades get the add, the result of the added part alone, and E0's result on the same trades."""
import sys, numpy as np, pandas as pd
_src = open("/home/claude/qlab/runs/research/checker_1219/faithful.py").read(); _ns = {}; exec(_src[:_src.index("\nrows = []")], _ns)
SIG_LIVE, m, IDX, O, H, L, C, A, cost, T, N = (_ns[k] for k in ("SIG_LIVE", "m", "IDX", "O", "H", "L", "C", "A", "cost", "T", "N"))
fill = m + 5; sig = np.where((fill >= 600) & (fill < 630), 0, SIG_LIVE)
def run(chk=None, dip=0.25, need=None, add=1.0):
    out = []; busy = -1
    for i in np.flatnonzero(sig):
        if i <= busy or i + 1 >= N or not np.isfinite(A[i]): continue
        s = sig[i]; e = O[i + 1]; cst = cost[i + 1]; a = A[i]; sd = max(45.0, 1.5 * a); stop = e - s * sd; want = stop; tgt = e + s * 9 * a; best = e; beon = False; r = None; worst = 0.0; addpx = None; pend = False
        for j in range(i + 1, N):
            k = (T[j] - T[i]) // 300
            if k > 36: r = (O[j], j); break
            if pend: addpx = O[j]; pend = False
            if (s == 1 and L[j] <= stop) or (s == -1 and H[j] >= stop):
                px = stop
                if (s == 1 and O[j] < stop) or (s == -1 and O[j] > stop): px = O[j]
                r = (px, j); break
            if (s == 1 and H[j] >= tgt) or (s == -1 and L[j] <= tgt):
                px = tgt
                if (s == 1 and O[j] > tgt) or (s == -1 and O[j] < tgt): px = O[j]
                r = (px, j); break
            if k >= 36: r = (C[j], j); break
            best = max(best, H[j]) if s == 1 else min(best, L[j]); worst = min(worst, s * ((L[j] if s == 1 else H[j]) - e))
            if chk is not None and addpx is None and not pend and k == chk and worst > -dip * a and (need is None or s * (C[j] - e) >= need * a): pend = True
            if not beon and s * (best - e) >= 25:
                beon = True
                if s * (e + s * cst - want) > 0: want = e + s * cst
            if beon:
                t_ = best - s * a
                if s * (t_ - want) > 0: want = t_
            if s * (C[j] - want) > 0 and s * (want - stop) > 0: stop = want
        if r is None: continue
        busy = r[1]; base = s * (r[0] - e) - cst; extra = add * (s * (r[0] - addpx) - cst) if addpx is not None else 0.0
        out.append({"t": IDX[i], "base": base, "extra": extra, "pts": base + extra, "size": 1 + (add if addpx is not None else 0), "added": addpx is not None})
    return pd.DataFrame(out)
PER = {"2020-22": ("2020", "2023"), "2023-25": ("2023", "2026"), "2026": ("2026", "2027")}
X = {"E0 live": {}, "N1 add at 30 min if no 0.25 ATR dip": dict(chk=6), "N2 add at 15 min if no dip": dict(chk=3), "N3 add at 30 min, no dip and +0.5 ATR": dict(chk=6, need=0.5), "N4 as N1, half size": dict(chk=6, add=0.5)}
out = []; b = None
for lab, kw in X.items():
    t = run(**kw); s = [f"{lab:38s}"]; v = []
    for nm, (a_, b_) in PER.items():
        x = t[(t.t >= a_) & (t.t < b_)]; ad = x[x.added]; v += [x.pts.sum(), x.pts.sum() / x["size"].sum()]
        s.append(f"{nm}: total {x.pts.sum():+6.0f} per unit of size {x.pts.sum()/x['size'].sum():+5.2f} | adds {len(ad):4d} ({100*len(ad)/len(x):.0f}%) added part {ad.extra.sum():+6.0f} ({(ad.extra.mean() if len(ad) else 0):+5.1f} each, won {100*(ad.extra>0).mean() if len(ad) else 0:.0f}%), base on those {ad.base.mean() if len(ad) else 0:+5.1f}")
    I = t[t.t < "2026"]; mon = I.groupby(I.t.dt.strftime("%Y-%m")).pts.sum(); v.append(mon.min()); s.append(f"worst month {mon.min():+5.0f}")
    if b is None: b = v
    else: s.append("PASS" if all(v[i] > b[i] for i in (0, 2, 4)) and all(v[i] >= b[i] for i in (1, 3, 5)) and v[6] >= 1.25 * b[6] else "no")
    out.append(" | ".join(s)); print(out[-1], flush=True)
open("/home/claude/qlab/runs/research/score_add_strength.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n")
