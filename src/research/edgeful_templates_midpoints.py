"""Doc 535 addendum - edgeful's published template slides (DK forwarded 31 Dec 12:49) give RANGES for each setting (tuned per weekday) and weekday
direction rules. Fixed before the run: every setting at the MIDPOINT of its published range; run (a) with the published weekday direction rules,
(b) both directions every day. QQQ for the $NQ templates, SPY for the $ES ones, 1-minute, 2016-Nov 2026, cost 0.87bp a side. One trade a day
(engulfing: every signal). Stop before target inside a bar. Also shown: their own window (17 Jun 2026 on) to see whether midpoints reproduce it."""
import numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
C = 0.87e-4
def sim(o, h, l, c, i, s, e, stop, tgt, trig=None, lock=None):
    for k in range(i, len(c)):
        if (l[k] <= stop) if s == 1 else (h[k] >= stop): return s * ((stop if k == i else (min(stop, o[k]) if s == 1 else max(stop, o[k]))) / e - 1) - 2 * C
        if k > i and ((h[k] >= tgt) if s == 1 else (l[k] <= tgt)): return s * (tgt / e - 1) - 2 * C
        if trig is not None and ((h[k] >= trig) if s == 1 else (l[k] <= trig)): stop = max(stop, lock) if s == 1 else min(stop, lock); trig = None
    return s * (c[-1] / e - 1) - 2 * C
# name: (market, range minutes, entry beyond edge, target, stop, trigger, lock, {weekday: sides})  all as fractions of the range; B both, L long, S short
B, L, S = (1, -1), (1,), (-1,)
T = {"NQ ORB breakout 30m": ("QQQ", 30, 0, .55, .75, None, None, {0: B, 1: L, 2: B, 3: B, 4: L}),
     "NQ ORB breakeven 30m": ("QQQ", 30, 0, .65, .75, .50, .25, {0: B, 1: L, 2: B, 3: B, 4: L}),
     "NQ IB breakout 30m": ("QQQ", 30, .25, .625, .625, None, None, {0: L, 1: B, 2: B, 3: L, 4: B}),
     "NQ IB breakeven 15m": ("QQQ", 15, .20, .625, .625, .375, .15, {0: B, 1: L, 2: B, 3: B, 4: B}),
     "ES ORB breakout 25m": ("SPY", 25, 0, .55, .25, None, None, {0: B, 1: L, 2: L, 3: B, 4: B}),
     "ES ORB high-win-rate 30m": ("SPY", 30, 0, .525, 1.25, None, None, {0: B, 1: S, 2: B, 3: S, 4: L}),
     "ES ORB breakeven 30m": ("SPY", 30, 0, .50, 1.95, .525, .075, {0: B, 1: S, 2: L, 3: B, 4: L}),
     "ES ORB breakeven 10m": ("SPY", 10, 0, .55, 1.95, .65, .025, {0: S, 1: B, 2: L, 3: L, 4: L}),
     "ES IB breakout 30m": ("SPY", 30, .125, .80, .50, None, None, {0: B, 1: B, 2: S, 3: B, 4: L})}
R = []
for mk in ("QQQ", "SPY"):
    d = pd.read_csv(f"data_alpaca/{mk}_1m.csv.gz", parse_dates=["ts"]).set_index("ts"); d.index = d.index.tz_convert("America/New_York"); d = d.between_time("09:30", "15:59")
    for day, g in d.groupby(d.index.date):
        day = pd.Timestamp(day); mins = (g.index.hour * 60 + g.index.minute - 570).values
        if len(g) < 370 or mins[0] != 0: continue
        o, h, l, c = g.open.values, g.high.values, g.low.values, g.close.values
        for nm, (m, rm, off, tp, sl, tr, lk, wd) in T.items():
            if m != mk: continue
            ir = int(np.searchsorted(mins, rm)); H, Lo = h[:ir].max(), l[:ir].min(); W = H - Lo
            if W <= 0: continue
            for tag, sides in (("published weekday sides", wd[day.weekday()]), ("both sides every day", B)):
                up = np.where(h[ir:] > H + off * W)[0] if 1 in sides else []; dn = np.where(l[ir:] < Lo - off * W)[0] if -1 in sides else []
                iu = up[0] + ir if len(up) else 10 ** 9; idn = dn[0] + ir if len(dn) else 10 ** 9
                if iu == idn: continue
                k, s = (iu, 1) if iu < idn else (idn, -1); lvl = H + off * W if s == 1 else Lo - off * W; e = max(lvl, o[k]) if s == 1 else min(lvl, o[k])
                r = sim(o, h, l, c, k, s, e, e - s * sl * W, e + s * tp * W, None if tr is None else e + s * tr * W, None if lk is None else e + s * lk * W); R.append((f"{nm} | {tag}", day, r * 1e4))
        if mk == "QQQ":      # NQ engulfing, 30-minute candles, NY session: target 1.375x, stop 1.125x of the candle; published: long only Monday, short only Tue-Fri
            nb = len(c) // 30
            for b in range(1, nb - 1):
                po, pc, co, cc = o[(b - 1) * 30], c[b * 30 - 1], o[b * 30], c[b * 30 + 29]; rg = h[b * 30:b * 30 + 30].max() - l[b * 30:b * 30 + 30].min()
                if rg > 0 and .005 <= rg / co <= .03 and np.sign(cc - co) == -np.sign(pc - po) != 0 and max(co, cc) >= max(po, pc) and min(co, cc) <= min(po, pc):
                    s = int(np.sign(cc - co)); j = b * 30 + 30; e = o[j]; r = sim(o, h, l, c, j, s, e, e - s * 1.125 * rg, e + s * 1.375 * rg) * 1e4
                    R.append(("NQ engulfing 30m NY | both sides every day", day, r))
                    if (day.weekday() == 0 and s == 1) or (day.weekday() > 0 and s == -1): R.append(("NQ engulfing 30m NY | published weekday sides", day, r))
X = pd.DataFrame(R, columns=["trade", "day", "bp"]); X["y"] = X.day.dt.year; X.to_csv("runs/research/maps/edgeful_templates_midpoints.csv.gz", index=False)
def ts(x): return x.mean() / (x.std() / len(x) ** .5) if len(x) > 5 and x.std() > 0 else np.nan
print(f"{'template at range midpoints':58s} {'n':>5s} {'bp':>6s} {'t':>5s} {'16-20':>6s} {'21-26':>6s} {'yrs+':>5s} {'won':>4s} | their window (17 Jun 2026 on): n, bp, won | 2016-25 only")
for nm, g in X.groupby("trade"):
    a, b = g[g.y <= 2020], g[g.y >= 2021]; yr = g.groupby("y").bp.sum(); w = g[g.day >= "2026-06-17"]; pre = g[g.y <= 2025]
    print(f"{nm:58s} {len(g):5d} {g.bp.mean():+6.1f} {ts(g.bp):+5.1f} {a.bp.mean():+6.1f} {b.bp.mean():+6.1f} {(yr>0).sum():2d}/{len(yr)} {(g.bp>0).mean():4.0%} | {len(w):3d} {w.bp.mean():+6.1f} {(w.bp>0).mean():4.0%} | {pre.bp.mean():+5.1f}")
