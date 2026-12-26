"""Doc 465 - DK 26 Dec 08:00: "Is there a way to reduce the underwater period or average down on entry"  SCORE, US Tech 100. RULES FIXED BEFORE THE RUN.
Doc 464: the average Score trade is about 1 point under water for its first 20-30 minutes and earns its money between one and three hours.
Same signals (live rule with the 10:00-10:29 NY block), live exit (breakeven +25, trail 1 ATR, 9 ATR target, 3-hour cap counted from the signal),
live-faithful mechanics. The stop PRICE is where live would put it (signal-entry price minus max(45, 1.5 ATR)) in every variant, so a better fill means
less risk, not a wider stop. CORRECTION before any result was reported: in the bar where a resting order fills, the bar's high/low may have come before the fill, so only that bar's
close is used for the breakeven/trail/target logic (the first run used the whole bar and flattered the pullback orders).
A resting order counts as filled only if the market trades THROUGH its price (or opens beyond it, filled at the open).
 E0  live: market order at the next bar's open
 P1  pullback order 0.25 ATR better than the E0 price, good for 30 minutes; no fill = no trade
 P2  pullback 0.5 ATR, 30 minutes          P3  pullback 1.0 ATR, 30 minutes          P4  pullback 0.5 ATR, good for 60 minutes
 D1  wait: market order 15 minutes later    D2  market order 30 minutes later
 A1  average down: half at market, half on a 0.5 ATR pullback order (30 min); if the pullback never fills the trade runs at half size
 A2  half at market, half on a 1.0 ATR pullback (60 min)
 A3  average down full: full size at market PLUS the same again at 1.0 ATR worse (60 min) (reported per unit of live stake, so it can exceed 1x risk)
Reported for 2020-22 / 2023-25 / 2026: trades, points per trade (per unit of live stake), total points, win rate, share of signals filled; worst
month 2020-25; and the average worst open loss before the best open profit ('under water', points). PASS (to DEMO as a candidate): more TOTAL points
than E0 in all three periods with the 2020-25 worst month no worse. A higher per-trade figure on fewer trades with a lower total is not a pass."""
import sys, numpy as np, pandas as pd
_src = open("/home/claude/qlab/runs/research/checker_1219/faithful.py").read(); _ns = {}; exec(_src[:_src.index("\nrows = []")], _ns)
SIG_LIVE, m, IDX, O, H, L, C, A, cost, T, N = (_ns[k] for k in ("SIG_LIVE", "m", "IDX", "O", "H", "L", "C", "A", "cost", "T", "N"))
fill = m + 5; sig = np.where((fill >= 600) & (fill < 630), 0, SIG_LIVE)
def run(mkt=1.0, delay=0, pull=None, pull_bars=6, pull_size=0.0):
    """mkt = size taken at market (at open of bar i+1+delay); pull = ATR distance of a resting order of pull_size, good for pull_bars bars."""
    out = []; busy = -1; nsig = 0
    for i in np.flatnonzero(sig):
        if i <= busy or i + 1 + delay >= N or not np.isfinite(A[i]): continue
        nsig += 1; s = sig[i]; a = A[i]; e0 = O[i + 1]; sd = max(45.0, 1.5 * a); stop = e0 - s * sd; want = stop; tgt = e0 + s * 9 * a
        legs = []; pfilled = False; best = None; beon = False; r = None; lim = None if pull is None else e0 - s * pull * a; mae = 0.0; mfe = 0.0; cst = cost[i + 1]
        for j in range(i + 1, N):
            k = (T[j] - T[i]) // 300
            if k > 36: r = (O[j], j); break
            if mkt > 0 and not any(g[2] == "m" for g in legs) and j >= i + 1 + delay:
                if j == i + 1 + delay: legs.append((O[j], mkt, "m"))
            if lim is not None and not any(g[2] == "p" for g in legs) and (j - i) <= pull_bars:
                if (s == 1 and O[j] < lim) or (s == -1 and O[j] > lim): legs.append((O[j], pull_size, "p"))
                elif (s == 1 and L[j] < lim) or (s == -1 and H[j] > lim): legs.append((lim, pull_size, "p"))
            if not legs:
                if k >= 36 or (lim is not None and mkt == 0 and (j - i) >= pull_bars): break
                continue
            avg = sum(p * q for p, q, _ in legs) / sum(q for _, q, _ in legs)
            if best is None: best = avg
            if (s == 1 and L[j] <= stop) or (s == -1 and H[j] >= stop):
                px = stop
                if (s == 1 and O[j] < stop) or (s == -1 and O[j] > stop): px = O[j]
                r = (px, j); break
            if not (any(g[2] == 'p' for g in legs) and not pfilled) and ((s == 1 and H[j] >= tgt) or (s == -1 and L[j] <= tgt)): r = (tgt, j); break
            if k >= 36: r = (C[j], j); break
            newfill = any(g[2] == "p" for g in legs) and not pfilled
            if newfill: pfilled = True
            hi_ = C[j] if newfill else (H[j] if s == 1 else L[j])   # in the bar where a resting order fills, the bar's extreme may have come BEFORE the fill: only its close counts
            best = max(best, hi_) if s == 1 else min(best, hi_); adv = s * ((L[j] if s == 1 else H[j]) - avg)
            if s * (best - avg) > mfe: mfe = s * (best - avg)
            elif adv < mae and mfe < 25: mae = adv
            if not beon and s * (best - avg) >= 25:
                beon = True
                if s * (avg + s * cst - want) > 0: want = avg + s * cst
            if beon:
                t_ = best - s * a
                if s * (t_ - want) > 0: want = t_
            if s * (C[j] - want) > 0 and s * (want - stop) > 0: stop = want
        if r is None or not legs:
            if legs and r is None: continue
            continue
        busy = r[1]; pts = sum(q * (s * (r[0] - p) - cst) for p, q, _ in legs); out.append({"t": IDX[i], "pts": pts, "size": sum(q for _, q, _ in legs), "mae": mae})
    d = pd.DataFrame(out); d.attrs["nsig"] = nsig; return d
PER = {"2020-22": ("2020", "2023"), "2023-25": ("2023", "2026"), "2026": ("2026", "2027")}
X = {"E0 live market": {}, "P1 pullback 0.25 ATR 30m": dict(mkt=0, pull=.25, pull_size=1), "P2 pullback 0.5 ATR 30m": dict(mkt=0, pull=.5, pull_size=1), "P3 pullback 1.0 ATR 30m": dict(mkt=0, pull=1, pull_size=1),
     "P4 pullback 0.5 ATR 60m": dict(mkt=0, pull=.5, pull_size=1, pull_bars=12), "D1 market 15 min later": dict(delay=3), "D2 market 30 min later": dict(delay=6),
     "A1 half + half at 0.5 ATR": dict(mkt=.5, pull=.5, pull_size=.5), "A2 half + half at 1.0 ATR 60m": dict(mkt=.5, pull=1, pull_size=.5, pull_bars=12), "A3 full + full at 1.0 ATR 60m": dict(mkt=1, pull=1, pull_size=1, pull_bars=12)}
out = []; base = None
for lab, kw in X.items():
    t = run(**kw); s = [f"{lab:30s}"]; v = []
    for nm, (a, b) in PER.items():
        x = t[(t.t >= a) & (t.t < b)]; v.append(x.pts.sum()); s.append(f"{nm}: n {len(x):4d} {x.pts.mean():+5.2f}/trade total {x.pts.sum():+6.0f} won {100*(x.pts>0).mean():.0f}%")
    I = t[t.t < "2026"]; mon = I.groupby(I.t.dt.strftime("%Y-%m")).pts.sum(); v.append(mon.min())
    s.append(f"worst month {mon.min():+5.0f} t(20-25) {I.pts.mean()/I.pts.std()*len(I)**.5:+.2f} | filled {100*len(t)/t.attrs['nsig']:.0f}% of signals, avg size {t['size'].mean():.2f}, under water {t.mae.mean():+.1f} pts")
    if base is None: base = v
    else: s.append("PASS" if all(v[i] > base[i] for i in range(3)) and v[3] >= base[3] else "no")
    out.append(" | ".join(s)); print(out[-1], flush=True)
open("/home/claude/qlab/runs/research/score_entry.txt", "w").write(__doc__ + "\n" + "\n".join(out) + "\n")
